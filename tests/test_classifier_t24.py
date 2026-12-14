"""Unit tests for Message Classifier edge cases - T24.

Comprehensive tests for edge cases:
- BR-1: Explicit sender wins over keyword urgency signals
- BR-2: Domain pattern matching (*@domain)
- BR-3: No sender file/empty senders list
- Edge case: Missing body_text handling

Trace IDs: BR-1, BR-2, BR-3
Task: T24: Unit Tests Classifier
"""

import pytest
from gmail_fetcher import RawMessage
from classifier import (
    MessageClassifier, classify_messages, Sender,
    MessageCategory, SenderTrust, ClassifiedMessage
)


class TestBR1ExplicitSenderWinsOverKeyword:
    """BR-1: Explicit sender trust should override keyword urgency signals.

    Edge case: A message from a trusted sender with low-urgency content
    should be classified as lower urgency than a message from an unknown
    sender with high-urgency keywords, based on sender trust levels.
    """

    def test_trusted_sender_overrides_low_urgency(self):
        """Trusted sender classification not degraded by low-urgency content."""
        trusted_sender = Sender(
            email="trusted@company.com",
            is_trusted=True
        )
        classifier = MessageClassifier([trusted_sender])

        raw_msg = RawMessage(
            message_id="msg-t24-001",
            thread_id="thread-t24-001",
            subject="Routine update",
            from_email="trusted@company.com",
            from_name="Trusted",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Just a regular update for your information."
        )

        classified = classifier._classify_single_message(raw_msg)
        # Explicit sender trust should be reflected in confidence
        assert classified.sender_trust == SenderTrust.TRUSTED
        assert classified.confidence >= 0.6  # Trust boosts confidence

    def test_flagged_sender_overrides_urgent_keywords(self):
        """Flagged sender classification not improved by urgent keywords."""
        flagged_sender = Sender(
            email="spammer@bad.com",
            is_flagged=True
        )
        classifier = MessageClassifier([flagged_sender])

        raw_msg = RawMessage(
            message_id="msg-t24-002",
            thread_id="thread-t24-002",
            subject="URGENT: Critical Issue - Action Required",
            from_email="spammer@bad.com",
            from_name="Spammer",
            date_iso="2026-12-14T10:00:00Z",
            body_text="This requires immediate action and is critical."
        )

        classified = classifier._classify_single_message(raw_msg)
        # Flagged status should override urgency keywords
        assert classified.sender_trust == SenderTrust.FLAGGED
        assert classified.confidence < 0.5  # Flagged reduces confidence despite urgency
        # But urgency keywords should still be detected
        assert classified.is_urgent  # Keywords are still detected
        assert "urgent" in classified.keywords_matched

    def test_trusted_sender_vs_unknown_untrusted_same_content(self):
        """Same urgent content from trusted vs untrusted sender shows trust impact."""
        trusted_sender = Sender(email="boss@company.com", is_trusted=True)
        classifier_trusted = MessageClassifier([trusted_sender])
        classifier_untrusted = MessageClassifier()

        urgent_msg_content = "URGENT: Critical deadline today - immediate action required"

        raw_msg_trusted = RawMessage(
            message_id="msg-t24-003a",
            thread_id="thread-t24-003",
            subject="URGENT: Critical Issue",
            from_email="boss@company.com",
            from_name="Boss",
            date_iso="2026-12-14T10:00:00Z",
            body_text=urgent_msg_content
        )

        raw_msg_untrusted = RawMessage(
            message_id="msg-t24-003b",
            thread_id="thread-t24-003",
            subject="URGENT: Critical Issue",
            from_email="stranger@unknown.com",
            from_name="Stranger",
            date_iso="2026-12-14T10:00:00Z",
            body_text=urgent_msg_content
        )

        classified_trusted = classifier_trusted._classify_single_message(raw_msg_trusted)
        classified_untrusted = classifier_untrusted._classify_single_message(raw_msg_untrusted)

        # Both should detect urgency keywords
        assert classified_trusted.is_urgent
        assert classified_untrusted.is_urgent

        # But trusted sender should have higher confidence
        assert classified_trusted.confidence > classified_untrusted.confidence
        assert classified_trusted.sender_trust == SenderTrust.TRUSTED
        assert classified_untrusted.sender_trust == SenderTrust.UNTRUSTED


class TestBR2DomainPatternMatching:
    """BR-2: Domain pattern matching support (*@domain).

    Edge case: Support for wildcard domain patterns in sender validation.
    E.g., *@company.com matches any email from that domain.
    """

    def test_domain_pattern_trusted_match(self):
        """Domain pattern *@company.com matches company.com senders."""
        # Create a trusted sender with domain pattern
        domain_sender = Sender(
            email="*@company.com",  # Domain pattern
            is_trusted=True
        )
        classifier = MessageClassifier([domain_sender])

        # Test with specific email from that domain
        raw_msg = RawMessage(
            message_id="msg-t24-100",
            thread_id="thread-t24-100",
            subject="Internal Communication",
            from_email="employee@company.com",
            from_name="Employee",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Internal message"
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should match domain pattern and trust
        assert classified.sender_trust == SenderTrust.TRUSTED

    def test_domain_pattern_flagged_match(self):
        """Domain pattern *@spammy.com matches and flags domain."""
        flagged_domain = Sender(
            email="*@spammy.com",  # Flagged domain pattern
            is_flagged=True
        )
        classifier = MessageClassifier([flagged_domain])

        raw_msg = RawMessage(
            message_id="msg-t24-101",
            thread_id="thread-t24-101",
            subject="Spam Message",
            from_email="sender@spammy.com",
            from_name="Spammer",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Buy now!"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.FLAGGED

    def test_domain_pattern_no_match_different_domain(self):
        """Domain pattern *@company.com does not match other domains."""
        trusted_domain = Sender(
            email="*@company.com",
            is_trusted=True
        )
        classifier = MessageClassifier([trusted_domain])

        raw_msg = RawMessage(
            message_id="msg-t24-102",
            thread_id="thread-t24-102",
            subject="External Message",
            from_email="sender@otherdomain.com",
            from_name="External",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Message"
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should not match - different domain
        assert classified.sender_trust == SenderTrust.UNTRUSTED

    def test_domain_pattern_exact_email_wins_over_domain_pattern(self):
        """Exact email match has precedence over domain pattern."""
        # Setup: Both domain pattern and exact email
        domain_pattern = Sender(email="*@company.com", is_trusted=True)
        exact_flagged = Sender(email="abuse@company.com", is_flagged=True)

        classifier = MessageClassifier([domain_pattern, exact_flagged])

        raw_msg = RawMessage(
            message_id="msg-t24-103",
            thread_id="thread-t24-103",
            subject="Message",
            from_email="abuse@company.com",
            from_name="Abuse",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Message"
        )

        classified = classifier._classify_single_message(raw_msg)
        # Exact email match (flagged) should take precedence
        assert classified.sender_trust == SenderTrust.FLAGGED


class TestBR3NoSenderFileEdgeCase:
    """BR-3: Classifier should work with no sender file (empty/None senders list).

    Edge case: When no trusted/flagged senders are configured, all senders
    should be treated as UNTRUSTED, but classification should continue normally.
    """

    def test_classify_with_no_senders_list(self):
        """Classification works with no senders list provided."""
        # No senders provided to constructor
        classifier = MessageClassifier(None)

        raw_msg = RawMessage(
            message_id="msg-t24-200",
            thread_id="thread-t24-200",
            subject="URGENT: Test",
            from_email="anyone@anywhere.com",
            from_name="Anyone",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Urgent message"
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should classify normally without senders list
        assert classified.sender_trust == SenderTrust.UNTRUSTED
        assert classified.is_urgent
        assert classified.category == MessageCategory.URGENT

    def test_classify_with_empty_senders_list(self):
        """Classification works with empty senders list."""
        # Empty senders list
        classifier = MessageClassifier([])

        raw_msg = RawMessage(
            message_id="msg-t24-201",
            thread_id="thread-t24-201",
            subject="Important Review",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Needs approval"
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.UNTRUSTED
        assert classified.category == MessageCategory.IMPORTANT

    def test_classify_messages_no_senders_multiple_messages(self):
        """Main entry point works with no senders list."""
        raw_messages = [
            RawMessage(
                message_id="msg-t24-202a",
                thread_id="thread-t24-202",
                subject="URGENT: Issue 1",
                from_email="sender1@test.com",
                from_name="Sender 1",
                date_iso="2026-12-14T10:00:00Z",
                body_text="Critical"
            ),
            RawMessage(
                message_id="msg-t24-202b",
                thread_id="thread-t24-203",
                subject="Regular Update",
                from_email="sender2@test.com",
                from_name="Sender 2",
                date_iso="2026-12-14T11:00:00Z",
                body_text="Update"
            ),
        ]

        # Call without senders
        classified = classify_messages(raw_messages)

        assert len(classified) == 2
        assert classified[0].sender_trust == SenderTrust.UNTRUSTED
        assert classified[0].is_urgent
        assert classified[1].sender_trust == SenderTrust.UNTRUSTED
        assert not classified[1].is_urgent

    def test_senders_override_in_classify_messages(self):
        """Senders list in classify_messages overrides constructor senders."""
        sender1 = Sender(email="sender1@test.com", is_trusted=True)
        sender2 = Sender(email="sender2@test.com", is_trusted=True)

        classifier = MessageClassifier([sender1])

        raw_msg = RawMessage(
            message_id="msg-t24-204",
            thread_id="thread-t24-204",
            subject="Test",
            from_email="sender2@test.com",
            from_name="Sender 2",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Message"
        )

        # First call with constructor senders
        classified1 = classifier.classify_messages([raw_msg])
        assert classified1[0].sender_trust == SenderTrust.UNTRUSTED

        # Second call with override senders
        classified2 = classifier.classify_messages([raw_msg], [sender2])
        assert classified2[0].sender_trust == SenderTrust.TRUSTED


class TestMissingBodyTextEdgeCase:
    """Edge case: Missing or empty body_text handling.

    BR-2/BR-3: Classifier should handle messages with missing/empty body_text
    gracefully, still classifying based on subject line.
    """

    def test_missing_body_text_urgent_subject(self):
        """Classification works with missing body_text, uses subject."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-300",
            thread_id="thread-t24-300",
            subject="URGENT: Critical Issue Requires Immediate Action",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""  # Empty body
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should still detect urgency from subject
        assert classified.is_urgent
        assert classified.category == MessageCategory.URGENT
        assert "urgent" in classified.keywords_matched

    def test_missing_body_text_newsletter_subject(self):
        """Newsletter detected from subject even with missing body."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-301",
            thread_id="thread-t24-301",
            subject="Weekly Newsletter - December 14",
            from_email="newsletter@test.com",
            from_name="Newsletter",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""  # No body
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.NEWSLETTER

    def test_missing_body_text_low_urgency(self):
        """Low-urgency message defaults to INFORMATIONAL with missing body."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-302",
            thread_id="thread-t24-302",
            subject="Regular Update",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""  # Empty body
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.INFORMATIONAL
        assert not classified.is_urgent

    def test_missing_body_text_followup(self):
        """Follow-up detected from subject with missing body."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-303",
            thread_id="thread-t24-303",
            subject="Follow up on project status",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.category == MessageCategory.FOLLOWUP

    def test_body_text_keywords_override_subject_absence(self):
        """Body keywords detected even when subject is empty."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-304",
            thread_id="thread-t24-304",
            subject="",  # Empty subject
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text="URGENT: This requires immediate action with critical deadline."
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should detect urgency from body
        assert classified.is_urgent
        assert classified.category == MessageCategory.URGENT

    def test_both_empty_subject_and_body(self):
        """Classification defaults gracefully with both empty."""
        classifier = MessageClassifier()

        raw_msg = RawMessage(
            message_id="msg-t24-305",
            thread_id="thread-t24-305",
            subject="",
            from_email="sender@test.com",
            from_name="Sender",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""
        )

        classified = classifier._classify_single_message(raw_msg)
        # Should default to informational
        assert classified.category == MessageCategory.INFORMATIONAL
        assert not classified.is_urgent
        assert len(classified.keywords_matched) == 0


class TestCombinedEdgeCases:
    """Combined edge cases testing multiple conditions together."""

    def test_trusted_sender_with_missing_body_urgent_subject(self):
        """Trusted sender + missing body + urgent subject."""
        trusted = Sender(email="boss@company.com", is_trusted=True)
        classifier = MessageClassifier([trusted])

        raw_msg = RawMessage(
            message_id="msg-t24-400",
            thread_id="thread-t24-400",
            subject="URGENT: Critical Decision",
            from_email="boss@company.com",
            from_name="Boss",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""  # Empty body
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.TRUSTED
        assert classified.is_urgent
        assert classified.category == MessageCategory.URGENT
        assert classified.confidence > 0.7  # High confidence

    def test_flagged_sender_no_senders_list_fallback(self):
        """Flagged sender with empty senders list falls back to untrusted."""
        classifier = MessageClassifier([])

        raw_msg = RawMessage(
            message_id="msg-t24-401",
            thread_id="thread-t24-401",
            subject="Message",
            from_email="spammer@bad.com",
            from_name="Spammer",
            date_iso="2026-12-14T10:00:00Z",
            body_text="Message"
        )

        classified = classifier._classify_single_message(raw_msg)
        # Not in flagged list, so untrusted
        assert classified.sender_trust == SenderTrust.UNTRUSTED

    def test_domain_pattern_with_urgent_subject_and_empty_body(self):
        """Domain pattern + urgent subject + empty body."""
        domain_trusted = Sender(email="*@company.com", is_trusted=True)
        classifier = MessageClassifier([domain_trusted])

        raw_msg = RawMessage(
            message_id="msg-t24-402",
            thread_id="thread-t24-402",
            subject="URGENT: Action Needed Today",
            from_email="employee@company.com",
            from_name="Employee",
            date_iso="2026-12-14T10:00:00Z",
            body_text=""
        )

        classified = classifier._classify_single_message(raw_msg)
        assert classified.sender_trust == SenderTrust.TRUSTED
        assert classified.is_urgent
        assert classified.confidence > 0.6


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
