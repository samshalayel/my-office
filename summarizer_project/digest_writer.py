"""
Digest Writer module for creating formatted digests from summaries.
Task T31: Slice 6 - Writer
Implements: write_digest(summaries, run_id) -> output_path
Groups summaries by importance and topic_hint, builds sections with emojis.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path


@dataclass
class DigestSummary:
    """Enhanced summary with importance and topic_hint for digest generation."""
    summary_text: str
    importance: str  # 'explicit', 'keyword', 'invoice', 'meeting', 'followup', 'other'
    topic_hint: str  # Category hint for grouping within importance level
    timestamp: str
    topics: Optional[List[str]] = None
    original_length: Optional[int] = None
    summary_length: Optional[int] = None


class DigestWriter:
    """
    Writes summaries to a formatted digest file.

    Process:
    1. Parse summaries with importance and topic_hint
    2. Group by importance level, then by topic_hint
    3. Build markdown sections with emoji headers
    4. Write to file and return path
    """

    # Emoji mapping for importance levels
    IMPORTANCE_EMOJIS = {
        'explicit': '🔴',
        'keyword': '🟡',
        'invoice': '📧',
        'meeting': '📅',
        'followup': '📝',
        'other': '📦'
    }

    # Order for importance levels (determines section order in output)
    IMPORTANCE_ORDER = [
        'explicit',
        'keyword',
        'invoice',
        'meeting',
        'followup',
        'other'
    ]

    def __init__(self, output_dir: str = "digests"):
        """
        Initialize DigestWriter.

        Args:
            output_dir: Directory where digests will be saved (default: "digests")
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _normalize_importance(self, importance: str) -> str:
        """
        Normalize importance value to known categories.

        Args:
            importance: Raw importance value

        Returns:
            Normalized importance from known categories, or 'other' if unknown
        """
        normalized = importance.lower().strip()
        if normalized in self.IMPORTANCE_EMOJIS:
            return normalized
        return 'other'

    def _build_digest_content(self, grouped_summaries: Dict[str, Dict[str, List[DigestSummary]]]) -> str:
        """
        Build markdown content for the digest.

        Args:
            grouped_summaries: Nested dict of {importance: {topic_hint: [summaries]}}

        Returns:
            Formatted markdown content
        """
        lines = []
        lines.append("# Digest Report")
        lines.append("")
        lines.append(f"Generated: {datetime.now().isoformat()}")
        lines.append("")

        # Iterate through importance levels in defined order
        for importance in self.IMPORTANCE_ORDER:
            if importance not in grouped_summaries:
                continue

            topics_dict = grouped_summaries[importance]
            emoji = self.IMPORTANCE_EMOJIS[importance]

            # Add section header with emoji
            importance_title = importance.replace('_', ' ').title()
            lines.append(f"## {emoji} {importance_title}")
            lines.append("")

            # Iterate through topic hints
            for topic_hint in sorted(topics_dict.keys()):
                summaries = topics_dict[topic_hint]

                # Add topic subsection
                lines.append(f"### {topic_hint}")
                lines.append("")

                # Add each summary
                for idx, summary in enumerate(summaries, 1):
                    lines.append(f"**{idx}. Summary**")
                    lines.append("")
                    lines.append(summary.summary_text)
                    lines.append("")

                    # Add metadata if available
                    metadata = []
                    if summary.topics:
                        metadata.append(f"Topics: {', '.join(summary.topics)}")
                    if summary.timestamp:
                        metadata.append(f"Time: {summary.timestamp}")

                    if metadata:
                        lines.append(f"*{' | '.join(metadata)}*")
                        lines.append("")

                lines.append("")

        # Remove trailing empty lines
        while lines and lines[-1] == "":
            lines.pop()

        return "\n".join(lines)

    def write_digest(self, summaries: List[Dict[str, Any]], run_id: str) -> str:
        """
        Group summaries by importance and topic_hint, then write to markdown file.

        Args:
            summaries: List of summary dictionaries with fields:
                - summary_text: str (required)
                - importance: str (required, one of: explicit, keyword, invoice, meeting, followup, other)
                - topic_hint: str (required, grouping category within importance)
                - timestamp: str (required or will use current time)
                - topics: List[str] (optional)
                - original_length: int (optional)
                - summary_length: int (optional)
            run_id: Unique identifier for this digest run (used in filename)

        Returns:
            Path to the generated digest file as string

        Raises:
            ValueError: If summaries list is empty or has invalid structure
            IOError: If file cannot be written
        """
        if not summaries:
            raise ValueError("Cannot write digest with empty summaries list")

        # Parse and validate summaries
        parsed_summaries = []
        for summary in summaries:
            if not isinstance(summary, dict):
                raise ValueError("Each summary must be a dictionary")

            if 'summary_text' not in summary:
                raise ValueError("Each summary must have 'summary_text' field")

            if 'importance' not in summary:
                raise ValueError("Each summary must have 'importance' field")

            if 'topic_hint' not in summary:
                raise ValueError("Each summary must have 'topic_hint' field")

            # Create DigestSummary object with normalized importance
            digest_summary = DigestSummary(
                summary_text=summary['summary_text'],
                importance=self._normalize_importance(summary['importance']),
                topic_hint=summary.get('topic_hint', 'Uncategorized'),
                timestamp=summary.get('timestamp', datetime.now().isoformat()),
                topics=summary.get('topics', None),
                original_length=summary.get('original_length', None),
                summary_length=summary.get('summary_length', None)
            )
            parsed_summaries.append(digest_summary)

        # Group by importance, then by topic_hint
        grouped: Dict[str, Dict[str, List[DigestSummary]]] = {}

        for summary in parsed_summaries:
            if summary.importance not in grouped:
                grouped[summary.importance] = {}

            if summary.topic_hint not in grouped[summary.importance]:
                grouped[summary.importance][summary.topic_hint] = []

            grouped[summary.importance][summary.topic_hint].append(summary)

        # Build markdown content
        content = self._build_digest_content(grouped)

        # Generate output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"digest_{run_id}_{timestamp}.md"
        output_path = self.output_dir / filename

        # Write to file
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except IOError as e:
            raise IOError(f"Failed to write digest file to {output_path}: {str(e)}")

        return str(output_path)
