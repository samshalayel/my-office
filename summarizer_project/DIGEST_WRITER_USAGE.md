# DigestWriter - Usage Guide

Task T31: Digest Writer (Slice 6)

## Overview

`DigestWriter` is a module for creating formatted markdown digests from summaries. It groups summaries by importance and topic_hint, then generates a formatted markdown report with emoji-decorated sections.

## Quick Start

```python
from digest_writer import DigestWriter

# Create writer with custom output directory
writer = DigestWriter(output_dir="digests")

# Prepare summaries with importance and topic_hint
summaries = [
    {
        'summary_text': 'Important action required',
        'importance': 'explicit',
        'topic_hint': 'Urgent Items',
        'timestamp': '2026-12-14T10:00:00',
        'topics': ['urgent', 'critical']
    },
    {
        'summary_text': 'Follow-up meeting scheduled',
        'importance': 'followup',
        'topic_hint': 'Actions',
        'timestamp': '2026-12-14T11:00:00'
    }
]

# Generate digest
output_path = writer.write_digest(summaries, 'daily_report')
print(f"Digest saved to: {output_path}")
```

## Importance Levels

Summaries are grouped by importance level, each with a unique emoji:

| Importance | Emoji | Usage |
|---|---|---|
| `explicit` | 🔴 | Critical, explicitly flagged items |
| `keyword` | 🟡 | Keyword-matched important items |
| `invoice` | 📧 | Financial/invoice-related items |
| `meeting` | 📅 | Meeting summaries and notes |
| `followup` | 📝 | Follow-up actions and reminders |
| `other` | 📦 | General, miscellaneous items |

## Input Format

Each summary should be a dictionary with these fields:

### Required Fields
- `summary_text` (str): The main content of the summary
- `importance` (str): One of the importance levels above (case-insensitive)
- `topic_hint` (str): Category/topic for grouping within importance level

### Optional Fields
- `timestamp` (str): ISO format timestamp (default: current time)
- `topics` (List[str]): List of topic tags/keywords
- `original_length` (int): Character count of original content
- `summary_length` (int): Character count of summary

## Output Format

The generated markdown file has this structure:

```markdown
# Digest Report

Generated: 2026-12-14T10:00:00

## 🔴 Explicit

### Topic 1

**1. Summary**

Summary content here...

*Topics: tag1, tag2 | Time: 2026-12-14T10:00:00*

### Topic 2

**1. Summary**

Another summary...

*Time: 2026-12-14T10:01:00*

## 📅 Meeting

...more sections...
```

## API Reference

### DigestWriter

```python
class DigestWriter:
    def __init__(self, output_dir: str = "digests"):
        """Initialize DigestWriter with output directory."""
        
    def write_digest(self, summaries: List[Dict[str, Any]], run_id: str) -> str:
        """
        Generate and write a digest file.
        
        Args:
            summaries: List of summary dictionaries
            run_id: Identifier for this digest run (used in filename)
            
        Returns:
            Path to the generated digest file
            
        Raises:
            ValueError: If summaries are empty or invalid
            IOError: If file cannot be written
        """
```

## Examples

### Example 1: Mixed Importance Levels

```python
from digest_writer import DigestWriter

writer = DigestWriter()

summaries = [
    {
        'summary_text': 'Critical security update required',
        'importance': 'explicit',
        'topic_hint': 'Security'
    },
    {
        'summary_text': 'Invoice from vendor ABC received',
        'importance': 'invoice',
        'topic_hint': 'Payments'
    },
    {
        'summary_text': 'Team standup notes',
        'importance': 'meeting',
        'topic_hint': 'Daily Syncs'
    }
]

path = writer.write_digest(summaries, 'morning_digest')
```

### Example 2: With Full Metadata

```python
from datetime import datetime

summaries = [
    {
        'summary_text': 'Q4 budget review completed',
        'importance': 'keyword',
        'topic_hint': 'Financial Planning',
        'timestamp': '2026-12-14T09:30:00',
        'topics': ['budget', 'planning', 'q4'],
        'original_length': 2500,
        'summary_length': 450
    }
]

path = writer.write_digest(summaries, 'weekly_report')
```

### Example 3: Error Handling

```python
try:
    path = writer.write_digest(summaries, 'report')
    print(f"Success! Digest at: {path}")
except ValueError as e:
    print(f"Invalid input: {e}")
except IOError as e:
    print(f"Cannot write file: {e}")
```

## Behavior Notes

1. **Grouping**: Summaries are first grouped by importance level (in canonical order), then by topic_hint within each level
2. **Sorting**: Topics are sorted alphabetically within each importance level
3. **Normalization**: Importance values are normalized to lowercase (case-insensitive input)
4. **Unknown Values**: Unknown importance values default to 'other'
5. **Timestamps**: Auto-generated if not provided
6. **Filenames**: Generated as `digest_{run_id}_{timestamp}.md`
7. **UTF-8**: All files are saved with UTF-8 encoding

## Testing

Run the test suite:

```bash
python -m pytest tests/test_digest_writer.py -v
```

Tests cover:
- Basic digest generation
- Grouping and sorting
- All emoji categories
- Error handling
- Edge cases (special characters, Unicode, large batches)
- File I/O operations

## Notes

- The DigestWriter creates the output directory if it doesn't exist
- Existing files are not overwritten (unique timestamp in filename)
- Empty summaries list raises ValueError
- Missing required fields raise ValueError
- Markdown special characters in summaries are preserved as-is
