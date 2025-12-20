"""Data classes for LiveJournal post data."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
import xmlrpc.client
import re


@dataclass
class LJComment:
    """Represents a single flattened LiveJournal comment."""

    comment_id: int
    parent_id: int | None
    poster: str | None
    date: datetime | None
    body: str
    level: int = 0  # Nesting depth in original tree


@dataclass
class LJPostMetadata:
    """Metadata for a LiveJournal post."""

    item_id: int
    ditem_id: int
    event_time: datetime | None
    subject: str | None
    url: str | None
    anum: int = 0

    @classmethod
    def from_event(cls, event: dict[str, Any]) -> "LJPostMetadata":
        """Create metadata from an event dictionary."""
        item_id = event.get('itemid', 0)
        anum = event.get('anum', 0)
        ditem_id = item_id * 256 + anum

        eventtime_str = event.get('eventtime')
        event_time = None
        if eventtime_str:
            try:
                event_time = datetime.strptime(eventtime_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                pass

        # Decode subject if it's binary
        subject = event.get('subject')
        if isinstance(subject, xmlrpc.client.Binary):
            subject = subject.data.decode('utf-8')
        elif subject is not None and not isinstance(subject, str):
            subject = str(subject)

        return cls(
            item_id=item_id,
            ditem_id=ditem_id,
            event_time=event_time,
            subject=subject,
            url=event.get('url'),
            anum=anum,
        )


@dataclass
class LJPostData:
    """
    Complete data for a LiveJournal post.

    Contains:
    - Post metadata (id, date, subject, url, etc.)
    - Post body split into fragments
    - Flattened list of all comments
    """

    metadata: LJPostMetadata
    body_fragments: list[str] = field(default_factory=list)
    comments: list[LJComment] = field(default_factory=list)

    # Clover image URL used as fragment separator in ivanov-petrov posts
    CLOVER_IMAGE_URL = "ic.pics.livejournal.com/ivanov_petrov/3659258/370917/370917"

    @staticmethod
    def split_body(body: str) -> list[str]:
        """
        Split post body into fragments by clover images.

        The clover image appears as <img> tags with the CLOVER_IMAGE_URL,
        used as separators in ivanov-petrov posts.

        Args:
            body: The post body text (HTML).

        Returns:
            List of non-empty body fragments.
        """

        if not body:
            return []

        # Split on clover image tags
        # Match <img> tags containing the clover image URL
        clover_pattern = re.compile(
            r'<img[^>]*' + re.escape(LJPostData.CLOVER_IMAGE_URL) + r'[^>]*>',
            re.IGNORECASE
        )

        fragments = clover_pattern.split(body)
        return [fragment.strip() for fragment in fragments if fragment.strip()]

    @staticmethod
    def flatten_comments(
        comments: list[dict[str, Any]],
        max_level: int | None,
        level: int = 0,
        parent_id: int | None = None
    ) -> list[LJComment]:
        """
        Recursively flatten a nested comment tree.

        Args:
            comments: List of comment dictionaries (may contain 'children').
            level: Current nesting depth.
            parent_id: ID of the parent comment.
            max_level: Maximum depth to traverse (None for unlimited).

        Returns:
            Flattened list of LJComment objects.
        """
        # Stop recursion if we've exceeded the max level
        if max_level is not None and level > max_level:
            return []

        result: list[LJComment] = []

        for comment in comments:
            comment_id = comment.get('dtalkid', 0)

            # Decode body if it's binary
            body = comment.get('body', '')
            if isinstance(body, xmlrpc.client.Binary):
                body = body.data.decode('utf-8')
            elif not isinstance(body, str):
                body = str(body)

            # Parse date
            date_str = comment.get('datepostunix') or comment.get('date')
            comment_date = None
            if isinstance(date_str, int):
                comment_date = datetime.fromtimestamp(date_str)
            elif isinstance(date_str, str):
                try:
                    comment_date = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    pass

            lj_comment = LJComment(
                comment_id=comment_id,
                parent_id=parent_id,
                poster=comment.get('poster') or comment.get('postername'),
                date=comment_date,
                body=body,
                level=level,
            )
            result.append(lj_comment)

            # Recursively process children
            children = comment.get('children', [])
            if children:
                result.extend(
                    LJPostData.flatten_comments(children, max_level, level + 1, comment_id)
                )

        return result
