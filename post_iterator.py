"""Iterator for traversing LiveJournal posts backward in time."""

from datetime import datetime
import re
from typing import Any, Iterator

import xmlrpc.client

from config import Config
from lj_cache import LJCache
from lj_data import LJPostData, LJPostMetadata
from lj_xml_client import LjXmlClient
from utils import as_list


# Keywords for filtering posts and comments (case-insensitive, whole words only)
KEYWORDS = ["Chat GPT", "GPT", "гопота", "LLM", "БЯМ", "ИИ", "AI", "нейросеть"]


def _build_keyword_pattern() -> re.Pattern[str]:
    """Build a regex pattern that matches any keyword as a whole word."""
    # Escape special regex characters and join with alternation
    escaped_keywords = [re.escape(kw) for kw in KEYWORDS]
    # Use word boundaries (\b) to match whole words only
    pattern = r'\b(' + '|'.join(escaped_keywords) + r')\b'
    return re.compile(pattern, re.IGNORECASE)


_KEYWORD_PATTERN = _build_keyword_pattern()


def contains_keyword(text: str) -> bool:
    """Check if text contains any of the keywords as a separate word (case-insensitive)."""
    if not text:
        return False
    return bool(_KEYWORD_PATTERN.search(text))


def filter_post_data(post_data: LJPostData) -> LJPostData:
    """
    Filter post data to include only body fragments and comments containing keywords.

    Args:
        post_data: The original post data.

    Returns:
        A new LJPostData with filtered body_fragments and comments.
    """
    filtered_fragments = [f for f in post_data.body_fragments if contains_keyword(f)]
    filtered_comments = [c for c in post_data.comments if contains_keyword(c.body)]

    return LJPostData(
        metadata=post_data.metadata,
        body_fragments=filtered_fragments,
        comments=filtered_comments,
    )


def is_valid_post(post_data: LJPostData) -> bool:
    """
    Check if the post satisfies filtering criteria.

    Returns False if:
    1. The subject does not contain at least 3 asterisks.
    2. OR both body fragments and comments are empty.
    """
    subject = post_data.metadata.subject or ""
    # Check for at least 3 asterisks in the subject
    if subject.count('*') < 3:
        return False

    # Check if both fragments and comments are empty
    if not post_data.body_fragments and not post_data.comments:
        return False

    return True


class PostIterator:
    """
    Iterator that yields LiveJournal posts backward in time.

    Skips posts dated in the future and iterates from the most recent post
    until reaching the specified start_date (inclusive).

    Args:
        server: XML-RPC server proxy for LiveJournal.
        auth: LJAuthenticator instance for authentication.
        usejournal: The journal username to fetch posts from.
        start_date: Stop iteration when reaching posts older than this date.
        batch_size: Number of posts to fetch per API call (max 50).
    """

    LJ_DATETIME_FORMAT = '%Y-%m-%d %H:%M:%S'
    MAX_BATCH_SIZE = 50

    def __init__(
        self,
        usejournal: str,
        start_date: datetime,
        config: Config,
    ):
        self._usejournal = usejournal
        self._start_date = start_date
        self._batch_size = min(config.batch_size, self.MAX_BATCH_SIZE)
        self.max_comment_level = config.max_comment_level
        self._config = config
        self.lj_client = LjXmlClient(config)
        self.cache = LJCache()

    def __iter__(self) -> Iterator[LJPostData]:
        """Iterate over posts from newest to oldest, skipping future posts."""
        # Start with current time to exclude future-dated posts at API level
        beforedate = datetime.now().strftime(self.LJ_DATETIME_FORMAT)

        while True:
            events = self._fetch_batch(beforedate)

            if not events:
                # No more events to fetch
                print(f"[PostIterator] Stopping: No events returned from API (beforedate={beforedate})")
                break

            oldest_eventtime: str | None = None

            for event in events:
                eventtime_str = event.get('eventtime', '')
                if not eventtime_str:
                    continue

                try:
                    eventtime = datetime.strptime(eventtime_str, self.LJ_DATETIME_FORMAT)
                except ValueError:
                    # Skip events with unparseable dates
                    continue

                # Track oldest event for pagination
                oldest_eventtime = eventtime_str

                # Stop if we've gone past the start date
                if eventtime < self._start_date:
                    print(f"[PostIterator] Stopping: Reached post older than start_date "
                          f"(eventtime={eventtime}, start_date={self._start_date})")
                    return

                post_data = self._retrieve_post(event)

                yield post_data

            # If no events had valid dates, stop
            if not oldest_eventtime:
                print(f"[PostIterator] Stopping: No events in batch had valid dates (batch_size={len(events)})")
                break

            # Set beforedate for next batch to fetch older posts
            # LiveJournal's beforedate is exclusive (returns posts strictly before this time)
            oldest_dt = datetime.strptime(oldest_eventtime, self.LJ_DATETIME_FORMAT)
            beforedate = oldest_eventtime

            # If we got fewer events than requested, we've likely reached the end
            # BUT only stop if the oldest event is also before our start_date
            # (to handle cases where the batch is naturally small but more posts exist)
            if len(events) < self._batch_size:
                # Check if the oldest event in this batch is before start_date
                # If so, we've truly reached the end of relevant posts
                if oldest_dt < self._start_date:
                    print(f"[PostIterator] Stopping: Small batch ({len(events)}/{self._batch_size}) "
                          f"and oldest event before start_date (oldest={oldest_dt}, start_date={self._start_date})")
                    break
                # Otherwise, there might be more posts - the batch was just small

    def _fetch_batch(self, beforedate: str) -> list[dict[str, Any]]:
        """
        Fetch a batch of posts from the API.

        Args:
            beforedate: Only fetch posts before this datetime string.

        Returns:
            List of event dictionaries.
        """

        response = self.lj_client.getevents(
            usejournal=self._usejournal,
            selecttype='lastn',
            howmany=self._batch_size,
            beforedate=beforedate,
        )

        if response is None:
            return []

        events = as_list(response.get('events', []))
        return events if events else []

    def _retrieve_post(self, event: dict[str, Any]) -> LJPostData:
        """Process a single post/event and fetch its comments.

        Returns:
            LJPostData containing metadata, body fragments, and flattened comments.
        """
        metadata = LJPostMetadata.from_event(event)

        cached = self.cache.get(metadata.ditem_id)

        if cached:
            print(f"\n[CACHE HIT] Post {metadata.ditem_id}: {metadata.subject}")
            return cached

        print("\n--- Event Data ---")
        print(f"Url: {metadata.url}")
        print(f"Date: {metadata.event_time}")
        print(f"Subject: {metadata.subject}")

        print(f"\nAttempting to get comments for ditemid: {metadata.ditem_id}")

        # Get post body and split into fragments
        body = event.get('event', '')
        if isinstance(body, xmlrpc.client.Binary):
            body = body.data.decode('utf-8')
        body_fragments = LJPostData.split_body(body)

        print("Requesting comments...")
        comments_result = self.lj_client.getcomments(
            journal=self._usejournal,
            ditemid=metadata.ditem_id,
            page=1,
        )

        flattened_comments = []
        if comments_result:
            comments = as_list(comments_result.get('comments', []))
            print(f"Successfully retrieved {len(comments) if comments else 0} top-level comments.")
            if comments:
                flattened_comments = LJPostData.flatten_comments(
                    comments,
                    max_level=self.max_comment_level
                )
                print(f"Flattened to {len(flattened_comments)} total comments (max_level={self.max_comment_level})")
        else:
            print(f"Comments result: {comments_result}")

        data = LJPostData(
            metadata=metadata,
            body_fragments=body_fragments,
            comments=flattened_comments,
        )

        result = filter_post_data(data)
        print(f"After filtering, {len(result.body_fragments)} fragments and {len(result.comments)} comments remain.")
        self.cache.put(result)
        return result


class BatchedPostIterator:
    """
    Iterator that yields batches of posts, grouped by month.

    Iterates over a PostIterator and accumulates posts until the month changes.
    When the month of the next post differs from the current batch, the current
    batch is yielded.
    """

    def __init__(self, post_iterator: Iterator[LJPostData]):
        self._post_iterator = post_iterator

    def __iter__(self) -> Iterator[list[LJPostData]]:
        current_batch: list[LJPostData] = []
        current_month_key = None

        for post in self._post_iterator:
            if not is_valid_post(post):
                continue

            post_date = post.metadata.event_time

            # Handle posts with no date (though unlikely given PostIterator logic)
            if post_date is None:
                current_batch.append(post)
                continue

            post_month_key = (post_date.year, post_date.month)

            if not current_batch:
                current_batch.append(post)
                current_month_key = post_month_key
            else:
                if post_month_key != current_month_key:
                    yield current_batch
                    current_batch = [post]
                    current_month_key = post_month_key
                else:
                    current_batch.append(post)

        if current_batch:
            yield current_batch
