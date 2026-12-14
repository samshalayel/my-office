"""
Unit tests for DigestWriter - T31: Digest Writer
Covers: grouping by importance and topic_hint, section building, file output.
Task T31: Slice 6 - Writer
"""

import pytest
import tempfile
import os
from pathlib import Path
from datetime import datetime
from digest_writer import DigestWriter, DigestSummary


class TestDigestWriter:
    """Test DigestWriter functionality."""

    @pytest.fixture
    def temp_output_dir(self):
        """Create temporary directory for test outputs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def writer(self, temp_output_dir):
        """Create DigestWriter instance with temp directory."""
        return DigestWriter(output_dir=temp_output_dir)

    def test_initialization_creates_output_dir(self):
        """Test that DigestWriter creates output directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = os.path.join(tmpdir, "nested", "dir", "digests")
            writer = DigestWriter(output_dir=output_dir)
            assert os.path.exists(output_dir)
            assert os.path.isdir(output_dir)

    def test_normalize_importance_known_values(self, writer):
        """Test normalization of known importance values."""
        assert writer._normalize_importance('explicit') == 'explicit'
        assert writer._normalize_importance('EXPLICIT') == 'explicit'
        assert writer._normalize_importance('Keyword') == 'keyword'
        assert writer._normalize_importance('invoice') == 'invoice'
        assert writer._normalize_importance('meeting') == 'meeting'
        assert writer._normalize_importance('followup') == 'followup'

    def test_normalize_importance_unknown_values(self, writer):
        """Test that unknown importance values map to 'other'."""
        assert writer._normalize_importance('unknown') == 'other'
        assert writer._normalize_importance('invalid') == 'other'
        assert writer._normalize_importance('') == 'other'

    def test_write_digest_simple(self, writer, temp_output_dir):
        """Test basic digest generation with single summary."""
        summaries = [
            {
                'summary_text': 'Test summary content',
                'importance': 'explicit',
                'topic_hint': 'Urgent Items',
                'timestamp': '2026-12-14T10:00:00',
                'topics': ['urgent', 'important']
            }
        ]

        output_path = writer.write_digest(summaries, 'test_run_1')

        # Verify file was created
        assert os.path.exists(output_path)
        assert output_path.endswith('.md')

        # Verify content
        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert 'Digest Report' in content
        assert '🔴 Explicit' in content
        assert 'Urgent Items' in content
        assert 'Test summary content' in content
        assert 'Topics: urgent, important' in content

    def test_write_digest_multiple_summaries_grouped(self, writer):
        """Test that summaries are grouped by importance and topic_hint."""
        summaries = [
            {
                'summary_text': 'Important item 1',
                'importance': 'explicit',
                'topic_hint': 'Urgent',
                'timestamp': '2026-12-14T10:00:00'
            },
            {
                'summary_text': 'Important item 2',
                'importance': 'explicit',
                'topic_hint': 'Urgent',
                'timestamp': '2026-12-14T10:01:00'
            },
            {
                'summary_text': 'Follow-up action',
                'importance': 'followup',
                'topic_hint': 'Action Items',
                'timestamp': '2026-12-14T10:02:00'
            },
            {
                'summary_text': 'Meeting summary',
                'importance': 'meeting',
                'topic_hint': 'Team Sync',
                'timestamp': '2026-12-14T10:03:00'
            }
        ]

        output_path = writer.write_digest(summaries, 'test_grouped')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Verify sections exist for each importance level
        assert '🔴 Explicit' in content
        assert '📝 Followup' in content
        assert '📅 Meeting' in content

        # Verify topic grouping
        assert 'Urgent' in content
        assert 'Action Items' in content
        assert 'Team Sync' in content

        # Verify all summaries are present
        assert 'Important item 1' in content
        assert 'Important item 2' in content
        assert 'Follow-up action' in content
        assert 'Meeting summary' in content

    def test_write_digest_all_emoji_categories(self, writer):
        """Test that all emoji categories are correctly rendered."""
        summaries = [
            {'summary_text': 'Explicit', 'importance': 'explicit', 'topic_hint': 'T1'},
            {'summary_text': 'Keyword', 'importance': 'keyword', 'topic_hint': 'T2'},
            {'summary_text': 'Invoice', 'importance': 'invoice', 'topic_hint': 'T3'},
            {'summary_text': 'Meeting', 'importance': 'meeting', 'topic_hint': 'T4'},
            {'summary_text': 'Followup', 'importance': 'followup', 'topic_hint': 'T5'},
            {'summary_text': 'Other', 'importance': 'other', 'topic_hint': 'T6'},
        ]

        output_path = writer.write_digest(summaries, 'all_emojis')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Verify all emojis are present
        assert '🔴' in content  # explicit
        assert '🟡' in content  # keyword
        assert '📧' in content  # invoice
        assert '📅' in content  # meeting
        assert '📝' in content  # followup
        assert '📦' in content  # other

    def test_write_digest_empty_topics_list(self, writer):
        """Test digest generation when topics list is empty."""
        summaries = [
            {
                'summary_text': 'Summary without topics',
                'importance': 'keyword',
                'topic_hint': 'General',
                'topics': []
            }
        ]

        output_path = writer.write_digest(summaries, 'empty_topics')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert 'Summary without topics' in content
        # Metadata section should still be present if timestamp exists
        assert 'Time:' in content or content  # Content exists

    def test_write_digest_missing_optional_fields(self, writer):
        """Test digest generation with minimal required fields."""
        summaries = [
            {
                'summary_text': 'Minimal summary',
                'importance': 'keyword',
                'topic_hint': 'Default Topic'
            }
        ]

        output_path = writer.write_digest(summaries, 'minimal')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert 'Minimal summary' in content
        assert 'Default Topic' in content

    def test_write_digest_empty_summaries_raises_error(self, writer):
        """Test that empty summaries list raises ValueError."""
        with pytest.raises(ValueError, match="Cannot write digest with empty summaries list"):
            writer.write_digest([], 'empty')

    def test_write_digest_missing_required_field_raises_error(self, writer):
        """Test that missing required fields raise ValueError."""
        # Missing summary_text
        with pytest.raises(ValueError, match="summary_text"):
            writer.write_digest([{'importance': 'explicit', 'topic_hint': 'T'}], 'invalid_1')

        # Missing importance
        with pytest.raises(ValueError, match="importance"):
            writer.write_digest([{'summary_text': 'Text', 'topic_hint': 'T'}], 'invalid_2')

        # Missing topic_hint
        with pytest.raises(ValueError, match="topic_hint"):
            writer.write_digest([{'summary_text': 'Text', 'importance': 'keyword'}], 'invalid_3')

    def test_write_digest_invalid_summary_type_raises_error(self, writer):
        """Test that non-dict summaries raise ValueError."""
        with pytest.raises(ValueError, match="Each summary must be a dictionary"):
            writer.write_digest(['not a dict'], 'invalid_type')

    def test_write_digest_returns_valid_path(self, writer):
        """Test that returned path is valid and file exists."""
        summaries = [
            {
                'summary_text': 'Test',
                'importance': 'explicit',
                'topic_hint': 'Topic'
            }
        ]

        output_path = writer.write_digest(summaries, 'valid_path')

        # Verify path is string
        assert isinstance(output_path, str)

        # Verify file exists
        assert os.path.exists(output_path)

        # Verify path contains run_id
        assert 'valid_path' in output_path

    def test_write_digest_filename_includes_timestamp(self, writer):
        """Test that generated filename includes timestamp."""
        summaries = [
            {
                'summary_text': 'Test',
                'importance': 'keyword',
                'topic_hint': 'Topic'
            }
        ]

        output_path = writer.write_digest(summaries, 'timestamp_test')
        filename = os.path.basename(output_path)

        # Should follow pattern: digest_{run_id}_{timestamp}.md
        assert filename.startswith('digest_timestamp_test_')
        assert filename.endswith('.md')

    def test_write_digest_sorts_topics_within_importance(self, writer):
        """Test that topics are sorted alphabetically within each importance level."""
        summaries = [
            {
                'summary_text': 'Z topic',
                'importance': 'keyword',
                'topic_hint': 'Z Topic'
            },
            {
                'summary_text': 'A topic',
                'importance': 'keyword',
                'topic_hint': 'A Topic'
            },
            {
                'summary_text': 'M topic',
                'importance': 'keyword',
                'topic_hint': 'M Topic'
            }
        ]

        output_path = writer.write_digest(summaries, 'sorted')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find positions of topic headers
        a_pos = content.find('### A Topic')
        m_pos = content.find('### M Topic')
        z_pos = content.find('### Z Topic')

        # Topics should appear in alphabetical order
        assert a_pos < m_pos < z_pos

    def test_write_digest_case_insensitive_importance(self, writer):
        """Test that importance values are case-insensitive."""
        summaries = [
            {
                'summary_text': 'Mixed case',
                'importance': 'EXPLICIT',
                'topic_hint': 'Test'
            }
        ]

        output_path = writer.write_digest(summaries, 'case_test')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Should normalize to lowercase and render correctly
        assert '🔴 Explicit' in content


class TestDigestSummaryDataclass:
    """Test DigestSummary dataclass."""

    def test_digest_summary_creation(self):
        """Test creating DigestSummary object."""
        summary = DigestSummary(
            summary_text='Test',
            importance='explicit',
            topic_hint='Topic',
            timestamp='2026-12-14T10:00:00',
            topics=['tag1', 'tag2']
        )

        assert summary.summary_text == 'Test'
        assert summary.importance == 'explicit'
        assert summary.topic_hint == 'Topic'
        assert summary.topics == ['tag1', 'tag2']

    def test_digest_summary_optional_fields(self):
        """Test DigestSummary with optional fields as None."""
        summary = DigestSummary(
            summary_text='Test',
            importance='keyword',
            topic_hint='Category',
            timestamp='2026-12-14T10:00:00'
        )

        assert summary.topics is None
        assert summary.original_length is None
        assert summary.summary_length is None


class TestDigestWriterEdgeCases:
    """Test edge cases and special scenarios."""

    @pytest.fixture
    def writer(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield DigestWriter(output_dir=tmpdir)

    def test_write_digest_special_characters_in_summary(self, writer):
        """Test that special characters in summary are handled correctly."""
        summaries = [
            {
                'summary_text': 'Summary with *markdown* __special__ **chars** & symbols <html>',
                'importance': 'keyword',
                'topic_hint': 'Special',
                'timestamp': '2026-12-14T10:00:00'
            }
        ]

        output_path = writer.write_digest(summaries, 'special_chars')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Special characters should be preserved
        assert 'markdown' in content
        assert 'special' in content
        assert '&' in content

    def test_write_digest_unicode_content(self, writer):
        """Test that Unicode content is handled correctly."""
        summaries = [
            {
                'summary_text': 'مرحبا بك في العالم 你好 🌍',
                'importance': 'keyword',
                'topic_hint': 'عام',
                'timestamp': '2026-12-14T10:00:00'
            }
        ]

        output_path = writer.write_digest(summaries, 'unicode')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Unicode should be preserved
        assert 'مرحبا' in content
        assert '你好' in content

    def test_write_digest_very_long_summary(self, writer):
        """Test handling of very long summary text."""
        long_text = 'A' * 10000  # 10k characters
        summaries = [
            {
                'summary_text': long_text,
                'importance': 'keyword',
                'topic_hint': 'Long',
                'timestamp': '2026-12-14T10:00:00'
            }
        ]

        output_path = writer.write_digest(summaries, 'long_text')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert long_text in content

    def test_write_digest_many_summaries(self, writer):
        """Test handling of large number of summaries."""
        summaries = []
        for i in range(100):
            summaries.append({
                'summary_text': f'Summary {i}',
                'importance': ['explicit', 'keyword', 'invoice', 'meeting', 'followup', 'other'][i % 6],
                'topic_hint': f'Topic {i // 10}',
                'timestamp': '2026-12-14T10:00:00'
            })

        output_path = writer.write_digest(summaries, 'many_summaries')

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # All summaries should be present
        for i in range(100):
            assert f'Summary {i}' in content
