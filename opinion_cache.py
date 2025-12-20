"""Simple file-based cache for AI opinion analysis results."""

import json
from pathlib import Path
from typing import Any

from ai_opinion_analysis import AIOpinionAnalysis


class OpinionCache:
    """
    Simple file-based cache for AIOpinionAnalysis results.

    Stores each analysis as a JSON file in the cache/opinions folder, keyed by post_id.
    """

    CACHE_DIR = "cache/opinions"

    def __init__(self, cache_dir: str | None = None):
        self._cache_dir = Path(cache_dir or self.CACHE_DIR)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, opinion_id: str) -> Path:
        """Get the cache file path for a given opinion_id."""
        return self._cache_dir / f"{opinion_id}.json"

    def get(self, opinion_id: str) -> AIOpinionAnalysis | None:
        """
        Retrieve cached opinion analysis.

        Returns:
            AIOpinionAnalysis if found in cache, None otherwise.
        """
        cache_path = self._get_cache_path(opinion_id)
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

    def put(self, analysis: AIOpinionAnalysis) -> None:
        """Store opinion analysis in cache."""
        cache_path = self._get_cache_path(analysis.opinion_id)
        data = self._serialize(analysis)
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def has(self, opinion_id: str) -> bool:
        """Check if an analysis is in the cache."""
        return self._get_cache_path(opinion_id).exists()

    def get_all(self) -> list[AIOpinionAnalysis]:
        """
        Retrieve all cached opinion analyses.

        Returns:
            List of all AIOpinionAnalysis objects in the cache.
            Corrupted cache files are skipped.
        """
        results = []
        for cache_path in self._cache_dir.glob("*.json"):
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                results.append(self._deserialize(data))
            except (json.JSONDecodeError, KeyError, ValueError):
                # Skip corrupted cache files
                continue
        return results

    def _serialize(self, analysis: AIOpinionAnalysis) -> dict[str, Any]:
        """Convert AIOpinionAnalysis to a JSON-serializable dict."""
        return {
            'opinion_id': analysis.opinion_id,
            'post_date_range': analysis.post_date_range,
            'opinions': analysis.opinions,
            'raw_response': analysis.raw_response,
            'post_ids': analysis.post_ids,
        }

    def _deserialize(self, data: dict[str, Any]) -> AIOpinionAnalysis:
        """Convert a dict back to AIOpinionAnalysis."""
        return AIOpinionAnalysis(
            opinion_id=data['opinion_id'],
            post_date_range=data.get('post_date_range', 'unknown'),
            opinions=data.get('opinions', []),
            raw_response=data.get('raw_response', ''),
            post_ids=data.get('post_ids', []),
        )
