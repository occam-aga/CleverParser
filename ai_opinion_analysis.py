"""
AI Opinion Analysis data classes.

Data structures for storing AI opinion analysis results.
"""

from dataclasses import dataclass, field


@dataclass
class AIOpinionAnalysis:
    """Result of AI opinion analysis for a post or a list of posts."""

    opinion_id: str
    post_date_range: str
    opinions: list[str] = field(default_factory=list)
    raw_response: str = ""
    post_ids: list[int] = field(default_factory=list)
