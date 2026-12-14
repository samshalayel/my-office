# T20: Message Classifier Implementation

## Overview
Implemented `classifier.py` with deterministic rule-based message classification for email triage.

**Task**: T20: classifier.py classify_messages  
**Status**: ✅ Complete  
**Branch**: task/task-z8uq9mtay9  
**Date**: 2026-12-14

## What Was Implemented

### 1. Core Classifier Module (`classifier.py`)

**Main Entry Point**: `classify_messages(raw_messages, senders) -> List[ClassifiedMessage]`

Returns a list of classified messages with:
- `message_id`, `thread_id`, `subject`, `from_email`, `from_name`, `date_iso`, `body_text` (from RawMessage)
- `category`: MessageCategory (URGENT, IMPORTANT, NEWSLETTER, FOLLOWUP, INFORMATIONAL)
- `sender_trust`: SenderTrust (TRUSTED, UNTRUSTED, FLAGGED)
- `urgency_score`: 0.0-1.0 (normalized)
- `is_urgent`: boolean (true only for truly urgent messages)
- `keywords_matched`: list of detected keywords
- `confidence`: 0.0-1.0 classification confidence

### 2. Business Rules Implementation

#### BR-1: Sender Validation
- **Input**: from_email, list of known Sender objects
- **Rules**:
  - If sender in trusted list → TRUSTED
  - If sender flagged as suspicious → FLAGGED
  - If sender unknown → UNTRUSTED
- **Algorithm**: Case-insensitive email matching against senders_dict
- **Impact**: Affects classification confidence and trust metrics

#### BR-2: Urgency Detection
- **Input**: Message subject and body text
- **Rules**:
  - Scan for URGENT keywords: urgent, asap, critical, emergency, immediate, action required, deadline, etc.
  - Scan for IMPORTANT keywords: important, attention, approval, confirm
  - Scan for FOLLOWUP keywords: follow up, reminder, etc.
  - Scan for UPDATE keywords: update (lower weight)
  - `is_urgent` = true only if URGENT_KEYWORDS present (score >= 1.0)
  - `urgency_score` includes all keywords (capped at 1.0)
- **Keyword Weights**:
  - URGENT_KEYWORDS: 1.5-2.0
  - IMPORTANT_KEYWORDS: 0.5-0.6
  - FOLLOWUP_KEYWORDS: 0.5-1.1
  - UPDATE_KEYWORDS: 0.3
  - ACTION_KEYWORDS: 0.4

#### BR-3: Category Classification
- **Algorithm**: Multi-tier classification based on keyword detection and urgency score
- **Categories**:
  1. **NEWSLETTER**: Messages with newsletter/digest/unsubscribe keywords
  2. **URGENT**: Messages with explicit urgent keywords or score >= 1.6
  3. **IMPORTANT**: Messages with important keywords and score >= 0.5
  4. **FOLLOWUP**: Messages with follow-up keywords and score >= 0.4
  5. **INFORMATIONAL**: Default for low-urgency messages (score < 0.4)

### 3. Key Classes

#### `Sender`
```python
Sender(email, name="", is_trusted=False, is_flagged=False)
```
- Represents a known email sender
- Used for BR-1 sender validation

#### `MessageClassifier`
- Main classifier class with BR-1/BR-2/BR-3 implementations
- Methods:
  - `classify_messages(raw_messages, senders)`: Classify multiple messages
  - `_classify_single_message(raw_message)`: Internal method for single message
  - `_validate_sender(from_email)`: BR-1 implementation
  - `_calculate_urgency(subject, body)`: BR-2 implementation
  - `_classify_category(subject, body, urgency_score, keywords)`: BR-3 implementation
  - `_calculate_confidence()`: Confidence scoring

#### `ClassifiedMessage`
Dataclass containing classified message with all metadata and classification results.

#### Enums
- `MessageCategory`: URGENT, IMPORTANT, NEWSLETTER, FOLLOWUP, INFORMATIONAL
- `SenderTrust`: TRUSTED, UNTRUSTED, FLAGGED

### 4. Test Suite (`test_classifier.py`)

**Test Classes**:
1. `TestBR1SenderValidation` (5 tests)
   - Trusted sender detection
   - Untrusted sender detection
   - Flagged sender detection
   - Case-insensitive matching
   - Senders list override

2. `TestBR2UrgencyDetection` (7 tests)
   - Urgent keywords detection
   - Multiple keywords accumulation
   - Important keywords detection
   - No urgency keywords
   - Case-insensitivity
   - Urgency score capping

3. `TestBR3CategoryClassification` (6 tests)
   - URGENT category
   - IMPORTANT category
   - NEWSLETTER category
   - FOLLOWUP category
   - INFORMATIONAL category
   - Special prefixes (RE:, FW:)

4. `TestEdgeCases` (4 tests)
   - Empty subject
   - Empty body
   - Very long text
   - Special characters

5. `TestConfidenceCalculation` (3 tests)
   - High confidence (trusted + urgent)
   - Low confidence (flagged sender)
   - Medium confidence (untrusted + no urgency)

6. `TestMainEntryPoint` (3 tests)
   - Multiple messages classification
   - Empty message list
   - No senders list

7. `TestIntegrationWithGmailFetcher` (1 test)
   - Full flow: GmailFetcher → Classifier

**Total**: 29 test cases covering all three business rules and edge cases

### 5. Classification Examples

#### Example 1: Urgent Email from Boss
```
Subject: URGENT: Critical Issue Fixed
From: boss@company.com
Body: "This requires immediate action."

Result:
- category: URGENT (urgent + critical + immediate keywords)
- sender_trust: TRUSTED (if boss is in senders list)
- is_urgent: True (urgent keywords present)
- urgency_score: 1.0 (capped)
- confidence: 0.9 (trusted sender + clear urgency)
```

#### Example 2: Newsletter
```
Subject: Weekly Newsletter - December 14
From: newsletter@company.com
Body: "This week's digest... To unsubscribe..."

Result:
- category: NEWSLETTER (newsletter + digest keywords)
- sender_trust: UNTRUSTED
- is_urgent: False
- urgency_score: 0.0
- confidence: 0.6
```

#### Example 3: Follow-up Email
```
Subject: Follow up on project status
From: colleague@company.com
Body: "Just following up on the previous discussion."

Result:
- category: FOLLOWUP (follow up keyword)
- sender_trust: UNTRUSTED
- is_urgent: False
- urgency_score: 1.1 (capped at 1.0)
- confidence: 0.5
```

## Design Decisions

1. **No LLM**: Pure deterministic rules, no machine learning or language models
2. **Keyword-Based**: Simple keyword matching with weights for scalability
3. **Case-Insensitive**: All keyword matching is case-insensitive for robustness
4. **Separated Urgency Signals**: `is_urgent` only uses URGENT_KEYWORDS; `urgency_score` includes all keywords
5. **Confidence Scoring**: Takes into account sender trust, urgency clarity, and category certainty
6. **Extensible**: Easy to add new keywords, adjust weights, or modify thresholds

## Files Delivered

✅ `classifier.py` - Main classifier implementation  
✅ `test_classifier.py` - Comprehensive test suite  
✅ `CLASSIFIER_IMPLEMENTATION.md` - This documentation  

## Running Tests

```bash
# Run all classifier tests
pytest test_classifier.py -v

# Run specific test class
pytest test_classifier.py::TestBR1SenderValidation -v

# Run with coverage
pytest test_classifier.py --cov=classifier
```

## Usage Example

```python
from gmail_fetcher import GmailFetcher
from classifier import classify_messages, Sender

# Fetch messages from Gmail
fetcher = GmailFetcher(gmail_api)
raw_messages, _ = fetcher.fetch_messages('token123')

# Define known senders
senders = [
    Sender(email="boss@company.com", is_trusted=True),
    Sender(email="spammer@bad.com", is_flagged=True),
]

# Classify messages
classified = classify_messages(raw_messages, senders)

# Process results
for msg in classified:
    if msg.is_urgent:
        print(f"🚨 URGENT: {msg.subject}")
    elif msg.category.value == "important":
        print(f"⚠️  IMPORTANT: {msg.subject}")
    elif msg.sender_trust.value == "flagged":
        print(f"🚫 SPAM: {msg.subject}")
```

## Compliance

✅ **C-1 (Contract)**: Takes RawMessage objects from GmailFetcher  
✅ **HR-1 (Hard Requirement)**: No network calls, no external APIs  
✅ **AGT-3 (Trace ID)**: Message classifier component implemented  
✅ **BR-1, BR-2, BR-3**: All business rules implemented and tested  
✅ **DEC-6**: Plain Python, no framework dependencies  
✅ **No LLM**: Deterministic rules only  

## Next Steps

1. Integration with email UI/display components
2. Configuration of sender lists (trusted/flagged)
3. Persistence of classification results
4. Batch classification for large message sets
5. Classification metrics/analytics

## Notes

- Keyword lists can be easily extended by modifying the class dictionaries
- Weights can be tuned based on user feedback or classification metrics
- The classifier is stateless - each call is independent
- Classification confidence can help with presentation/sorting in UI
