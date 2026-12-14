"""Unit tests for Message Classifier - T20.

Tests:
- BR-1: Sender validation (trusted/untrusted/flagged)
- BR-2: Urgency detection (keyword patterns)
- BR-3: Message category classification
- Edge cases: empty messages, missing fields, boundary conditions
- Integration: full classify_messages flow
"""

import pytest
from datetime import datetime, timezone
from dataclasses import replace
from gmail_fetcher import RawMessage, create_mock_gmail_message, GmailFetcher, MockGmailAPI
from classifier import (
    MessageClassifier, classify_messages, Sender,
    MessageCategory, SenderTrust, ClassifiedMessage
)


class TestBR1SenderValidation:
    """BR-1: Test sender validation logic."""

    def test_trusted_sender(self):
        """Test classification of message from trusted sender."""
        trusted_sender = Sender(
            email="trusted@company.com",
            name="Trusted Person",
            is_trusted=True
        )
        classifier = MessageClassifier([trusted_sender])

        raw_msg = RawMessage(
            message_id="msg-001",
            thread_id="thread-001",
            subject="Test",
            from_email="trusted@company.com",
            from_name="Trusted Person",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.TRUSTED
        assert classified.confidence >= 0.6  # Trusted senders boost confidence

    def test_untrusted_sender(self):
        """Test classification of message from unknown sender."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-002",
            thread_id="thread-002",
            subject="Unknown Sender",
            from_email="unknown@example.com",
            from_name="Unknown Person",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.UNTRUSTED

    def test_flagged_sender(self):
        """Test classification of message from flagged sender."""
        flagged_sender = Sender(
            email="spammer@bad.com",
            name="Spammer",
            is_flagged=True
        )
        classifier = MessageClassifier([flagged_sender])

        raw_msg = RawMessage(
            message_id="msg-003",
            thread_id="thread-003",
            subject="Spam",
            from_email="spammer@bad.com",
            from_name="Spammer",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.FLAGGED
        assert classified.confidence < 0.5  # Flagged senders reduce confidence

    def test_sender_email_case_insensitive(self):
        """Test that sender matching is case-insensitive."""
        trusted_sender = Sender(
            email="Trusted@Company.com",
            name="Trusted",
            is_trusted=True
        )
        classifier = MessageClassifier([trusted_sender])

        raw_msg = RawMessage(
            message_id="msg-004",
            thread_id="thread-004",
            subject="Test",
            from_email="TRUSTED@COMPANY.COM",
            from_name="Trusted",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.TRUSTED

    def test_sender_list_override(self):
        """Test that classify_messages can override senders list."""
        sender1 = Sender(email="sender1@test.com", is_trusted=True)
        classifier = MessageClassifier([sender1])

        raw_msg = RawMessage(
            message_id="msg-005",
            thread_id="thread-005",
            subject="Test",
            from_email="sender2@test.com",
            from_name="Sender 2",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        # First classification with original senders
        classified = classifier.classify_messages([raw_msg])
        assert classified[0].sender_trust == SenderTrust.UNTRUSTED

        # Now override with new senders
        sender2 = Sender(email="sender2@test.com", is_trusted=True)
        classified = classifier.classify_messages([raw_msg], [sender2])
        assert classified[0].sender_trust == SenderTrust.TRUSTED


class TestBR2UrgencyDetection:
    """BR-2: Test urgency detection from keywords."""

    def test_urgent_keywords(self):
        """Test detection of urgent keywords."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-100",
            thread_id="thread-100",
            subject="URGENT: Critical Issue",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="This requires immediate action."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.is_urgent
        assert classified.urgency_score >= 1.0
        assert len(classified.keywords_matched) > 0
        assert "urgent" in classified.keywords_matched

    def test_asap_keyword(self):
        """Test detection of ASAP keyword."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-101",
            thread_id="thread-101",
            subject="Need Review ASAP",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Please review this ASAP."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.is_urgent
        assert "asap" in classified.keywords_matched

    def test_multiple_urgent_keywords(self):
        """Test that multiple keywords accumulate urgency."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-102",
            thread_id="thread-102",
            subject="URGENT: Critical Emergency - Action Required Today",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Immediate action needed with critical deadline."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.urgency_score > 2.0  # Multiple keywords stack
        assert len(classified.keywords_matched) > 1

    def test_important_keywords(self):
        """Test detection of important (but not urgent) keywords."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-103",
            thread_id="thread-103",
            subject="Important Review Needed",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="This requires your attention and approval."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.urgency_score >= 0.5
        assert classified.urgency_score < 1.0  # Not urgent, but has signals

    def test_no_urgent_keywords(self):
        """Test message with no urgency keywords."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-104",
            thread_id="thread-104",
            subject="Regular Update",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="This is just a regular update for your information."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert not classified.is_urgent
        assert classified.urgency_score < 1.0

    def test_case_insensitive_keywords(self):
        """Test that keyword matching is case-insensitive."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-105",
            thread_id="thread-105",
            subject="URGENT",  # All caps
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Needs IMMEDIATE attention"  # Mixed case
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.is_urgent
        assert "urgent" in classified.keywords_matched

    def test_urgency_cap_at_1_0(self):
        """Test that urgency_score is capped at 1.0 in ClassifiedMessage."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-106",
            thread_id="thread-106",
            subject="URGENT CRITICAL IMMEDIATE ACTION REQUIRED",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Emergency deadline asap critical."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.urgency_score <= 1.0  # Capped in output


class TestBR3CategoryClassification:
    """BR-3: Test message category classification."""

    def test_category_urgent(self):
        """Test classification as URGENT."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-200",
            thread_id="thread-200",
            subject="URGENT: Critical Issue",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Requires immediate action."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.URGENT

    def test_category_important(self):
        """Test classification as IMPORTANT."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-201",
            thread_id="thread-201",
            subject="Important: Review Required",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Please review and approve this."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.IMPORTANT

    def test_category_newsletter(self):
        """Test classification as NEWSLETTER."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-202",
            thread_id="thread-202",
            subject="Weekly Newsletter - December 14",
            from_email="newsletter@company.com",
            from_name="Newsletter",
            date_iso="2026-12-14T10:00:00Z",
            body_text="This week's digest: ... To unsubscribe click here."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.NEWSLETTER

    def test_category_followup(self):
        """Test classification as FOLLOWUP."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-203",
            thread_id="thread-203",
            subject="Follow up on project status",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Just following up on the previous discussion."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.FOLLOWUP

    def test_category_informational(self):
        """Test classification as INFORMATIONAL."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-204",
            thread_id="thread-204",
            subject="System Status Update",
            from_email="admin@test.com",
            from_name="System",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Regular status update: All systems operational."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.INFORMATIONAL

    def test_category_re_prefix(self):
        """Test that RE: prefix is handled correctly."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-205",
            thread_id="thread-205",
            subject="Re: Previous Discussion",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Thanks for the update."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category in [MessageCategory.FOLLOWUP, MessageCategory.INFORMATIONAL]


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_subject(self):
        """Test classification with empty subject."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-300",
            thread_id="thread-300",
            subject="",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Message with no subject."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.message_id == "msg-300"
        assert classified.category != MessageCategory.UNKNOWN

    def test_empty_body(self):
        """Test classification with empty body."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-301",
            thread_id="thread-301",
            subject="URGENT: Issue",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.is_urgent
        assert "urgent" in classified.keywords_matched

    def test_very_long_subject_and_body(self):
        """Test classification with very long text."""
        classifier = MessageClassifier()

        long_body = "Information " * 1000
        raw_msg = RawMessage(
            message_id="msg-302",
            thread_id="thread-302",
            subject="Normal subject",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=long_body
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.INFORMATIONAL

    def test_special_characters_in_subject(self):
        """Test classification with special characters."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-303",
            thread_id="thread-303",
            subject="[URGENT!!!] Critical Problem @#$%",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body text"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert "urgent" in classified.keywords_matched


class TestConfidenceCalculation:
    """Test confidence score calculation."""

    def test_confidence_trusted_sender_urgent(self):
        """Test high confidence with trusted sender + urgent message."""
        trusted_sender = Sender(email="boss@company.com", is_trusted=True)
        classifier = MessageClassifier([trusted_sender])

        raw_msg = RawMessage(
            message_id="msg-400",
            thread_id="thread-400",
            subject="URGENT: Critical Decision Needed",
            from_email="boss@company.com",
            from_name="Boss",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Requires immediate action."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.confidence > 0.7  # High confidence

    def test_confidence_flagged_sender(self):
        """Test reduced confidence with flagged sender."""
        flagged_sender = Sender(email="suspicious@bad.com", is_flagged=True)
        classifier = MessageClassifier([flagged_sender])

        raw_msg = RawMessage(
            message_id="msg-401",
            thread_id="thread-401",
            subject="URGENT: Click here now!",
            from_email="suspicious@bad.com",
            from_name="Suspicious",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.confidence < 0.3  # Very low confidence

    def test_confidence_untrusted_sender_no_urgency(self):
        """Test moderate confidence with untrusted sender, no urgency."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-402",
            thread_id="thread-402",
            subject="Regular Message",
            from_email="stranger@unknown.com",
            from_name="Stranger",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Just wanted to say hello."
        )

        classified = classifier._classify_single_message(raw_msg)
        assert 0.3 <= classified.confidence <= 0.6


class TestMainEntryPoint:
    """Test the main classify_messages entry point."""

    def test_classify_multiple_messages(self):
        """Test classifying multiple messages at once."""
        sender1 = Sender(email="trusted@test.com", is_trusted=True)

        raw_messages = [
            RawMessage(
                message_id="msg-500",
                thread_id="thread-500",
                subject="URGENT: Issue 1",
                from_email="trusted@test.com",
                from_name="Trusted",
                date_iso="2026-12-14T10:00:00Z",
                body_text="Critical issue."
            ),
            RawMessage(
                message_id="msg-501",
                thread_id="thread-501",
                subject="Regular Update",
                from_email="unknown@test.com",
                from_name="Unknown",
                date_iso="2026-12-14T11:00:00Z",
                body_text="Just an update."
            ),
        ]

        classified = classify_messages(raw_messages, [sender1])

        assert len(classified) == 2
        assert classified[0].is_urgent
        assert classified[0].sender_trust == SenderTrust.TRUSTED
        assert not classified[1].is_urgent
        assert classified[1].sender_trust == SenderTrust.UNTRUSTED

    def test_classify_empty_list(self):
        """Test classifying empty message list."""
        classified = classify_messages([])
        assert classified == []

    def test_classify_no_senders(self):
        """Test classification without senders list."""
        raw_msg = RawMessage(
            message_id="msg-502",
            thread_id="thread-502",
            subject="Test",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Body"
        )

        classified = classify_messages([raw_msg])
        assert len(classified) == 1
        assert classified[0].sender_trust == SenderTrust.UNTRUSTED


class TestIntegrationWithGmailFetcher:
    """Integration tests with GmailFetcher output."""

    def test_classify_fetched_messages(self):
        """Test classifying messages from GmailFetcher."""
        # Create mock Gmail messages
        mock_messages = [
            {
                'id': 'msg-600',
                'threadId': 'thread-600',
                'snippet': 'Urgent action needed',
                'payload': {
                    'headers': [
                        {'name': 'Subject', 'value': 'URGENT: Critical Issue'},
                        {'name': 'From', 'value': 'boss@company.com'},
                        {'name': 'Date', 'value': 'Mon, 14 Dec 2026 10:00:00 +0000'},
                    ],
                    'parts': [
                        {
                            'mimeType': 'text/plain',
                            'body': {'data': 'Please fix this immediately.'}
                        }
                    ]
                }
            }
        ]

        # Fetch messages
        api = MockGmailAPI(mock_messages)
        fetcher = GmailFetcher(api)
        raw_messages, _ = fetcher.fetch_messages('test_token')

        # Classify
        trusted = Sender(email="boss@company.com", is_trusted=True)
        classified = classify_messages(raw_messages, [trusted])

        assert len(classified) == 1
        assert classified[0].is_urgent
        assert classified[0].sender_trust == SenderTrust.TRUSTED
        assert classified[0].subject == "URGENT: Critical Issue"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
