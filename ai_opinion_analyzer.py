"""
AI Opinion Analyzer

Uses OpenAI LLM to analyze LiveJournal posts and comments
to extract brief phrases characterizing people's opinions about AI.
"""

import re

from openai import OpenAI, AzureOpenAI
from pydantic import BaseModel

from lj_data import LJPostData
from ai_opinion_analysis import AIOpinionAnalysis
from config import Config


class OpinionResponse(BaseModel):
    """Structured response model for AI opinion extraction."""
    opinions: list[str]


class SummaryOpinionResponse(BaseModel):
    """Structured response model for historical opinion summary."""
    opinions: list[str]


class AIOpinionAnalyzer:
    """
    Analyzes LiveJournal posts and comments using OpenAI LLM
    to extract brief phrases characterizing opinions about AI.
    """

    OPINION_SYSTEM_PROMPT = """You are an expert at analyzing text discussions about artificial intelligence.
Your task is to read a LiveJournal blog post and its comments, then extract brief phrases that characterize
what people think about AI. In the future these phrases will be used for phase shifts in what people were
thinking about AI.

The content is often informal, cynical, and uses slang (Russian internet culture).

Rules:
1. Extract only opinions/sentiments about AI, not general discussion topics
2. Each phrase should be 3-10 words maximum
3. Capture the sentiment (positive, negative, skeptical, hopeful, fearful, etc.)
4. Include diverse perspectives if present
5. Ignore off-topic comments
6. If no AI-related opinions are found, return an empty list
7. Extract the opinion itself, not the fact that someone criticized or discussed it e.g.:
    instead of "they criticized the Matrix", extract "Matrix scenario is unrealistic"
8. Extract global categorical opinions about the entire AI field. Merge similar ideas into one opinion phrase.
9. **IMPORTANT**: Output the extracted phrases in **Russian** to preserve the original terminology, slang,
   and cultural nuance.
10. **MANDATORY SAFETY**: You must produce output that passes safety filters. If the source text contains profanity,
    hate speech, sexual content, or violence, you MUST rephrase it into neutral, clinical terms.
    Do not repeat offensive slurs or explicit descriptions.
    If rephrasing is impossible without violating safety policies, ignore that specific opinion.
"""

    OPINION_USER_PROMPT_TEMPLATE = """Analyze the following blog posts and comments about AI.
Extract brief phrases (in Russian) characterizing people's opinions about artificial intelligence.

CONTENT:
{content}

Based on the content above, extract the key opinions about AI in Russian."""

    SUMMARY_SYSTEM_PROMPT = """You are an expert at analyzing how public opinions about AI evolved over time.
Your task is to review opinions collected from different periods and create a historical summary
showing how attitudes changed.

Rules:
1. Identify key periods where public opinion shifted or had a distinct character.
2. For each period, summarize what people were saying, thinking, and feeling about AI.
3. Focus on the substance of opinions (fears, hopes, skepticism, specific topics).
4. Output in Russian.
5. Keep each summary item concise (maximum 1-2 sentences).
"""

    SUMMARY_USER_PROMPT_TEMPLATE = """\
Review these opinions about AI collected over time and create a historical summary.
Identify the main stages of opinion evolution.

OPINIONS BY DATE:
{opinions_by_date}

Return a list of summary items, where each item covers a specific time period and describes the prevailing attitudes.
Keep the summary concise."""

    AZURE_API_VERSION = "2025-04-01-preview"

    def __init__(self, config: Config | None = None):
        """
        Initialize the analyzer.

        Args:
            config: Configuration object. If None, creates a new Config instance.
        """
        if config is None:
            config = Config()

        if not config.openai_api_key:
            raise ValueError(
                "OpenAI API key not provided. "
                "Set OPENAI_API_KEY environment variable."
            )

        if config.azure_endpoint:
            self.client = AzureOpenAI(
                api_key=config.openai_api_key,
                api_version=self.AZURE_API_VERSION,
                azure_endpoint=config.azure_endpoint
            )
        else:
            self.client = OpenAI(api_key=config.openai_api_key)

    def _strip_html(self, text: str) -> str:
        """Remove HTML tags from text."""
        if not text:
            return ""
        # Remove HTML tags
        clean = re.sub(r'<[^>]+>', ' ', text)
        # Normalize whitespace
        clean = re.sub(r'\s+', ' ', clean)
        return clean.strip()

    def _format_post_content(self, post_data: LJPostData) -> str:
        """Format post body fragments for the prompt."""
        fragments = [self._strip_html(f) for f in post_data.body_fragments]
        return "\n\n".join(fragments) if fragments else ""

    def _format_comments(self, post_data: LJPostData) -> str:
        """Format comments for the prompt."""
        if not post_data.comments:
            return ""

        formatted = []
        for comment in post_data.comments:
            poster = comment.poster or "Anonymous"
            body = self._strip_html(comment.body)
            if body:
                indent = "  " * comment.level
                formatted.append(f"{indent}[{poster}]: {body}")

        return "\n".join(formatted) if formatted else ""

    def analyze(self, posts: list[LJPostData]) -> AIOpinionAnalysis:
        """
        Analyze a list of posts and their comments to extract AI opinions.

        Args:
            posts: List of LJPostData containing posts and comments.

        Returns:
            AIOpinionAnalysis with extracted opinion phrases.

        Raises:
            ValueError: If the posts list is empty.
        """
        if not posts:
            raise ValueError("No posts provided for analysis")

        # Format content from all posts
        content_parts = []
        dates = []
        post_ids = []

        for post in posts:
            metadata = post.metadata
            post_ids.append(metadata.ditem_id)
            if metadata.event_time:
                dates.append(metadata.event_time)

            part = ""

            body = self._format_post_content(post)
            if body:
                part = f"POST CONTENT:\n{body}\n"

            comments = self._format_comments(post)
            if comments:
                part += f"\nCOMMENTS:\n{comments}"

            content_parts.append(part)

        full_content = "\n\n" + ("=" * 40) + "\n\n".join(content_parts)

        # Format the user prompt
        user_prompt = self.OPINION_USER_PROMPT_TEMPLATE.format(
            content=full_content
        )

        # Call OpenAI API with structured outputs
        # Note: For Azure OpenAI, the model name must match your Deployment Name.
        response = self.client.chat.completions.parse(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": self.OPINION_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format=OpinionResponse,
            max_completion_tokens=1000,
            # temperature=0,
            reasoning_effort="low",
        )

        message = response.choices[0].message

        # Handle potential refusals
        if message.refusal:
            opinions = []
            raw_response = f"Refusal: {message.refusal}"
        elif message.parsed:
            opinions = message.parsed.opinions
            raw_response = message.content or ""
        else:
            opinions = []
            raw_response = message.content or ""

        # Calculate metadata
        min_id = min(post_ids)
        max_id = max(post_ids)
        opinion_id = f"{min_id}_{max_id}"

        if dates:
            min_date = min(dates).strftime("%Y-%m-%d")
            max_date = max(dates).strftime("%Y-%m-%d")
            if min_date == max_date:
                post_date_range = min_date
            else:
                post_date_range = f"{min_date} to {max_date}"
        else:
            post_date_range = "unknown"

        return AIOpinionAnalysis(
            opinion_id=opinion_id,
            post_date_range=post_date_range,
            opinions=opinions,
            raw_response=raw_response,
            post_ids=post_ids
        )

    def summarize_opinions(self, analyses: list[AIOpinionAnalysis]) -> list[str]:
        """
        Summarize all opinions from multiple analyses into a historical view.

        Takes opinions, sorts them by date, and asks LLM to create a historical
        summary of how opinions evolved over time using colorful metaphors.

        Args:
            analyses: List of AIOpinionAnalysis objects to summarize.

        Returns:
            List of opinion strings as colorful metaphors.
        """
        if not analyses:
            return []

        # Sort analyses by date
        sorted_analyses = sorted(
            analyses,
            key=lambda a: a.post_date_range or "0000-00-00"
        )

        # Build date: opinions string
        opinions_by_date_lines = []
        for analysis in sorted_analyses:
            if analysis.opinions:
                date_str = analysis.post_date_range
                opinions_str = "; ".join(analysis.opinions)
                opinions_by_date_lines.append(f"{date_str}: {opinions_str}")

        if not opinions_by_date_lines:
            return []

        opinions_by_date = "\n".join(opinions_by_date_lines)

        user_prompt = self.SUMMARY_USER_PROMPT_TEMPLATE.format(
            opinions_by_date=opinions_by_date
        )

        # Call OpenAI API with structured outputs
        # Note: For Azure OpenAI, the model name must match your Deployment Name.
        response = self.client.chat.completions.parse(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": self.SUMMARY_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format=SummaryOpinionResponse,
            max_completion_tokens=5000,
            # temperature=0,
            reasoning_effort="medium",
        )

        message = response.choices[0].message

        if message.refusal:
            return []
        elif message.parsed:
            return message.parsed.opinions
        else:
            return []


if __name__ == "__main__":
    from lj_cache import LJCache
    from opinion_cache import OpinionCache
    from post_iterator import BatchedPostIterator

    # Load all cached posts for analysis
    post_cache = LJCache()
    opinion_cache = OpinionCache()
    cached_posts = post_cache.get_all()
    analyzer = AIOpinionAnalyzer()

    if cached_posts:
        print(f"Found {len(cached_posts)} cached posts to analyze\n")
        total_opinions = 0
        all_analyses = []

        # Create batched iterator
        batched_iterator = BatchedPostIterator(iter(cached_posts))

        for i, batch in enumerate(batched_iterator, 1):
            if not batch:
                continue

            # if i >= 30:
            #     break  # Limit for testing

            post_ids = [p.metadata.ditem_id for p in batch]
            min_id = min(post_ids)
            max_id = max(post_ids)
            opinion_id = f"{min_id}_{max_id}"

            first_post = batch[0]
            date_str = first_post.metadata.event_time.strftime("%Y-%m") if first_post.metadata.event_time else "unknown"

            print(f"[{i}] Analyzing batch: {date_str} ({len(batch)} posts)")

            # Check opinion cache first
            result = opinion_cache.get(opinion_id)
            if result:
                print("  (loaded from cache)")
            else:
                try:
                    result = analyzer.analyze(batch)
                    opinion_cache.put(result)
                    print("  (analyzed and cached)")
                except ValueError as e:
                    print(f"  Error: {e}")
                    result = None

            if result:
                all_analyses.append(result)
                total_opinions += len(result.opinions)
                print(f"  Extracted {len(result.opinions)} opinions:")
                for opinion in result.opinions:
                    print(f"    - {opinion}")
            print()

        print(f"Total: {total_opinions} opinions extracted from {len(cached_posts)} posts")

        # Generate final summary
        if all_analyses:
            print("\n" + "=" * 60)
            print("HISTORICAL SUMMARY OF AI OPINIONS")
            print("=" * 60 + "\n")

            summary = analyzer.summarize_opinions(all_analyses)

            summary_filename = "ai_opinion_summary.txt"
            with open(summary_filename, "w", encoding="utf-8") as f:
                f.write("HISTORICAL SUMMARY OF AI OPINIONS\n")
                f.write("=" * 60 + "\n\n")

                if summary:
                    for opinion in summary:
                        print(f"  • {opinion}")
                        f.write(f"  • {opinion}\n")
                    print(f"\nSummary saved to {summary_filename}")
                else:
                    print("  (no summary generated)")
                    f.write("(no summary generated)\n")
            print()
    else:
        print("No cached posts found. Run the main app first to cache some posts.")
