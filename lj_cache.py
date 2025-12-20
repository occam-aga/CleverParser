"""Simple file-based cache for LJ post data."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from lj_data import LJComment, LJPostData, LJPostMetadata


class LJCache:
    """
    Simple file-based cache for LJPostData.

    Stores each post as a JSON file in the cache folder, keyed by ditem_id.
    """

    CACHE_DIR = "cache/posts"
    DATETIME_FORMAT = '%Y-%m-%d %H:%M:%S'

    def __init__(self, cache_dir: str | None = None):
        self._cache_dir = Path(cache_dir or self.CACHE_DIR)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, ditem_id: int) -> Path:
        """Get the cache file path for a given ditem_id."""
        return self._cache_dir / f"{ditem_id}.json"

    def get(self, ditem_id: int) -> LJPostData | None:
        """
        Retrieve cached post data.

        Returns:
            LJPostData if found in cache, None otherwise.
        """
        cache_path = self._get_cache_path(ditem_id)
        if not cache_path.exists():
            return None

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return self._deserialize(data)
        except (json.JSONDecodeError, KeyError, ValueError):
            # Corrupted cache file, remove it
            cache_path.unlink(missing_ok=True)
            return None

    def put(self, post_data: LJPostData) -> None:
        """Store post data in cache."""
        cache_path = self._get_cache_path(post_data.metadata.ditem_id)
        data = self._serialize(post_data)
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def has(self, ditem_id: int) -> bool:
        """Check if a post is in the cache."""
        return self._get_cache_path(ditem_id).exists()

    def get_all(self) -> list[LJPostData]:
        """
        Retrieve all cached posts.

        Returns:
            List of all LJPostData objects in the cache.
            Corrupted cache files are skipped.
        """
        posts = []
        for cache_file in self._cache_dir.glob("*.json"):
            try:
                ditem_id = int(cache_file.stem)
                post = self.get(ditem_id)
                if post is not None:
                    posts.append(post)
            except ValueError:
                # Filename is not a valid ditem_id, skip
                continue
        return posts

    def _serialize(self, post_data: LJPostData) -> dict[str, Any]:
        """Convert LJPostData to a JSON-serializable dict."""
        event_time = post_data.metadata.event_time
        return {
            'metadata': {
                'item_id': post_data.metadata.item_id,
                'ditem_id': post_data.metadata.ditem_id,
                'event_time': event_time.strftime(self.DATETIME_FORMAT) if event_time else None,
                'subject': post_data.metadata.subject,
                'url': post_data.metadata.url,
                'anum': post_data.metadata.anum,
            },
            'body_fragments': post_data.body_fragments,
            'comments': [
                {
                    'comment_id': c.comment_id,
                    'parent_id': c.parent_id,
                    'poster': c.poster,
                    'date': c.date.strftime(self.DATETIME_FORMAT) if c.date else None,
                    'body': c.body,
                    'level': c.level,
                }
                for c in post_data.comments
            ],
        }

    def _deserialize(self, data: dict[str, Any]) -> LJPostData:
        """Convert a dict back to LJPostData."""
        meta = data['metadata']
        event_time = None
        if meta.get('event_time'):
            event_time = datetime.strptime(meta['event_time'], self.DATETIME_FORMAT)

        metadata = LJPostMetadata(
            item_id=meta['item_id'],
            ditem_id=meta['ditem_id'],
            event_time=event_time,
            subject=meta.get('subject'),
            url=meta.get('url'),
            anum=meta.get('anum', 0),
        )

        comments = []
        for c in data.get('comments', []):
            comment_date = None
            if c.get('date'):
                comment_date = datetime.strptime(c['date'], self.DATETIME_FORMAT)
            comments.append(LJComment(
                comment_id=c['comment_id'],
                parent_id=c.get('parent_id'),
                poster=c.get('poster'),
                date=comment_date,
                body=c.get('body', ''),
                level=c.get('level', 0),
            ))

        return LJPostData(
            metadata=metadata,
            body_fragments=data.get('body_fragments', []),
            comments=comments,
        )
