"""
LiveJournal AI Research App

This app analyzes the history of AI discussions on LiveJournal to extract
the evolution of how people perceive artificial intelligence over time.
"""

import xmlrpc.client
from time import sleep

from config import Config
from lj_data import LJPostData
from post_iterator import PostIterator, BatchedPostIterator
from ai_opinion_analyzer import AIOpinionAnalyzer
from ai_opinion_analysis import AIOpinionAnalysis
from opinion_cache import OpinionCache


class LJAIResearchApp:
    """
    Main application class for researching AI discussions on LiveJournal.

    Traverses posts backward in time, caches results, and tracks
    the evolution of AI-related discussions.
    """

    def __init__(self, config: Config):
        self.config = config

        self.iterator = PostIterator(
            usejournal=config.usejournal,
            start_date=config.start_date,
            config=config,
        )

    def run(self):
        """Run the research process."""
        print("=" * 60)
        print("LiveJournal AI Research App")
        print("=" * 60)
        print(f"Journal: {self.config.usejournal}")
        print(f"Start date: {self.config.start_date.strftime('%Y-%m-%d')}")
        print(f"Batch size: {self.config.batch_size}")
        print(f"Max comment level: {self.config.max_comment_level}")
        if self.config.max_posts > 0:
            print(f"Max posts: {self.config.max_posts}")
        print("-" * 60)

        analyzer = AIOpinionAnalyzer()
        opinion_cache = OpinionCache()
        opinions: list[AIOpinionAnalysis] = []

        # Create batched iterator
        batched_iterator = BatchedPostIterator(iter(self.iterator))

        count = 0
        try:
            for batch in batched_iterator:
                if not batch:
                    continue

                # Print batch info
                first_post = batch[0]
                if first_post.metadata.event_time:
                    date_str = first_post.metadata.event_time.strftime("%Y-%m")
                else:
                    date_str = "unknown"
                print(f"\\nProcessing batch: {date_str} ({len(batch)} posts)")

                # Print individual post summaries and update count
                for post_data in batch:
                    count += 1
                    self._print_post_summary(count, post_data)

                # Analyze batch for AI opinions (use cache if available)
                post_ids = [p.metadata.ditem_id for p in batch]
                min_id = min(post_ids)
                max_id = max(post_ids)
                opinion_id = f"{min_id}_{max_id}"

                cached_analysis = opinion_cache.get(opinion_id)
                if cached_analysis:
                    print("   [OPINION CACHE HIT]")
                    analysis = cached_analysis
                    opinions.append(analysis)
                else:
                    print("   [ANALYZING BATCH]")
                    analysis = analyzer.analyze(batch)
                    opinion_cache.put(analysis)
                    opinions.append(analysis)

                if analysis and analysis.opinions:
                    print(f"   Opinions: {analysis.opinions}")

                # Check post limit
                if self.config.max_posts > 0 and count >= self.config.max_posts:
                    print(f"\\n... (reached max posts limit: {self.config.max_posts})")
                    break

                sleep(self.config.request_delay)

            if opinions:
                print("\n" + "=" * 60)
                print("HISTORICAL SUMMARY OF AI OPINIONS")
                print("=" * 60 + "\n")

                summary = analyzer.summarize_opinions(opinions)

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

        except xmlrpc.client.Fault as err:
            print(f"\nXML-RPC Fault: {err.faultCode} - {err.faultString}")
        except KeyboardInterrupt:
            print("\n\nInterrupted by user.")
        except Exception as e:
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()

        self._print_summary(count, opinions)

    def _print_post_summary(self, count: int, post_data: LJPostData):
        """Print a summary of a processed post."""
        print(f"\n{count}. [{post_data.metadata.event_time}] {post_data.metadata.subject}")
        print(f"   URL: {post_data.metadata.url}, Body fragments: {len(post_data.body_fragments)},"
              f" Comments: {len(post_data.comments)}")

    def _print_summary(self, count: int, opinions: list[AIOpinionAnalysis]):
        """Print final summary."""
        print("-" * 60)
        print(f"Total posts processed: {count}")
        print(f"Total opinions collected: {sum(len(a.opinions) for a in opinions)}")
        print("=" * 60)


def main():
    """Main entry point."""
    config = Config()
    app = LJAIResearchApp(config)
    app.run()


if __name__ == "__main__":
    main()
