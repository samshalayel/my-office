"""Message Classifier - T20 deterministic rules-based classification.

Implements AGT-3 classifier with business rules:
- BR-1: Message source validation (sender authentication)
- BR-2: Urgency/importance detection (keyword patterns)
- BR-3: Message category detection (content classification)

No LLM - purely deterministic rule-based classification.
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum
import re


class MessageCategory(Enum):
    """Message category classifications."""
    URGENT = "urgent"           # Requires immediate action
    IMPORTANT = "important"     # High priority, action needed
    INFORMATIONAL = "info"      # For reference/information
    FOLLOWUP = "followup"       # Follow-up or reminder
    NEWSLETTER = "newsletter"   # Newsletter/broadcast
    UNKNOWN = "unknown"         # Cannot classify


class SenderTrust(Enum):
    """Sender trust levels."""
    TRUSTED = "trusted"         # Known sender
    UNTRUSTED = "untrusted"     # Unknown sender
    FLAGGED = "flagged"         # Previously marked as spam/suspicious


@dataclass
class ClassifiedMessage:
    """Classified email message."""
    message_id: str
    thread_id: str
    subject: str
    from_email: str
    from_name: str
    date_iso: str
    body_text: str
    category: MessageCategory      # BR-3: Category classification
    sender_trust: SenderTrust      # BR-1: Sender validation
    urgency_score: float           # BR-2: 0.0-1.0 urgency level
    is_urgent: bool                # BR-2: True if urgent
    keywords_matched: List[str]    # Matched urgency keywords
    confidence: float              # Classification confidence (0.0-1.0)


class Sender:
    """Sender metadata for classification."""

    def __init__(self, email: str, name: str = "", is_trusted: bool = False, is_flagged: bool = False):
        """Initialize sender.

        Args:
            email: Email address
            name: Display name (optional)
            is_trusted: Whether sender is in trusted list
            is_flagged: Whether sender is flagged as suspicious
        """
        self.email = email.lower()  # Normalize to lowercase
        self.name = name
        self.is_trusted = is_trusted
        self.is_flagged = is_flagged


class MessageClassifier:
    """Deterministic message classifier using business rules."""

    # BR-2: Urgency keywords for classification
    URGENT_KEYWORDS = {
        'urgent': 2.0,
        'asap': 1.9,
        'immediate': 1.9,
        'critical': 1.8,
        'emergency': 1.8,
        'action required': 1.7,
        'deadline': 1.6,
        'today': 1.5,
        'immediately': 1.5,
    }

    IMPORTANT_KEYWORDS = {
        'important': 0.6,
        'significant': 0.5,
        'attention': 0.5,
        'approval': 0.6,
        'confirm': 0.5,
    }

    FOLLOWUP_KEYWORDS = {
        'follow up': 1.1,
        'reminder': 1.0,
        're:': 0.5,
    }

    UPDATE_KEYWORDS = {
        'update': 0.3,
    }

    NEWSLETTER_KEYWORDS = {
        'newsletter': 1.5,
        'digest': 1.4,
        'daily report': 1.3,
        'weekly summary': 1.3,
        'unsubscribe': 1.4,
    }

    # Action words that don't indicate urgency by themselves
    ACTION_KEYWORDS = {
        'review': 0.4,
    }

    def __init__(self, senders: Optional[List[Sender]] = None):
        """Initialize classifier with known senders.

        Args:
            senders: List of Sender objects for BR-1 validation
        """
        self.senders_dict = {}
        if senders:
            for sender in senders:
                self.senders_dict[sender.email.lower()] = sender

    def classify_messages(self, raw_messages: List, senders: Optional[List[Sender]] = None) -> List[ClassifiedMessage]:
        """Classify raw messages using deterministic business rules.

        Args:
            raw_messages: List of RawMessage objects from GmailFetcher
            senders: Optional list of Sender objects (overrides constructor senders)

        Returns:
            List of ClassifiedMessage objects with classifications
        """
        if senders:
            self.senders_dict = {}
            for sender in senders:
                self.senders_dict[sender.email.lower()] = sender

        classified = []
        for raw_msg in raw_messages:
            classified_msg = self._classify_single_message(raw_msg)
            classified.append(classified_msg)

        return classified

    def _classify_single_message(self, raw_message) -> ClassifiedMessage:
        """Classify a single message.

        Applies business rules:
        - BR-1: Sender validation (trusted/untrusted/flagged)
        - BR-2: Urgency detection (keywords, patterns)
        - BR-3: Category classification (urgent/important/info/etc)
        """
        # BR-1: Sender validation
        sender_trust = self._validate_sender(raw_message.from_email)

        # BR-2: Urgency scoring from subject and body
        urgency_score, keywords_matched, is_urgent = self._calculate_urgency(
            raw_message.subject,
            raw_message.body_text
        )

        # BR-3: Category classification
        category = self._classify_category(
            raw_message.subject,
            raw_message.body_text,
            urgency_score,
            keywords_matched
        )

        # Calculate confidence
        confidence = self._calculate_confidence(sender_trust, urgency_score, category)

        return ClassifiedMessage(
            message_id=raw_message.message_id,
            thread_id=raw_message.thread_id,
            subject=raw_message.subject,
            from_email=raw_message.from_email,
            from_name=raw_message.from_name,
            date_iso=raw_message.date_iso,
            body_text=raw_message.body_text,
            category=category,
            sender_trust=sender_trust,
            urgency_score=min(1.0, urgency_score),  # Cap at 1.0
            is_urgent=is_urgent,
            keywords_matched=keywords_matched,
            confidence=confidence
        )

    def _validate_sender(self, from_email: str) -> SenderTrust:
        """BR-1: Validate sender against known list.

        Returns:
            TRUSTED if sender is in trusted list
            FLAGGED if sender is marked as suspicious
            UNTRUSTED otherwise
        """
        email_lower = from_email.lower()

        if email_lower in self.senders_dict:
            sender = self.senders_dict[email_lower]
            if sender.is_flagged:
                return SenderTrust.FLAGGED
            if sender.is_trusted:
                return SenderTrust.TRUSTED

        return SenderTrust.UNTRUSTED

    def _calculate_urgency(self, subject: str, body_text: str) -> tuple[float, List[str], bool]:
        """BR-2: Calculate urgency score from keywords and patterns.

        Returns:
            (urgency_score: 0.0-2.0+, matched_keywords: List[str], is_urgent: bool)

        Note: is_urgent only checks URGENT_KEYWORDS (critical/emergency/asap/etc),
        while urgency_score includes all keywords for category classification.
        """
        combined_text = (subject + " " + body_text).lower()

        urgency_score = 0.0
        urgent_score = 0.0  # For is_urgent flag (only URGENT keywords)
        keywords_matched = []

        # Check urgent keywords (URGENT_KEYWORDS only count for is_urgent flag)
        for keyword, weight in self.URGENT_KEYWORDS.items():
            if keyword in combined_text:
                urgency_score += weight
                urgent_score += weight
                keywords_matched.append(keyword)

        # Check important keywords
        for keyword, weight in self.IMPORTANT_KEYWORDS.items():
            if keyword in combined_text:
                urgency_score += weight
                keywords_matched.append(keyword)

        # Check follow-up keywords (slight boost)
        for keyword, weight in self.FOLLOWUP_KEYWORDS.items():
            if keyword in combined_text:
                urgency_score += weight
                keywords_matched.append(keyword)

        # Check update keywords (minimal boost)
        for keyword, weight in self.UPDATE_KEYWORDS.items():
            if keyword in combined_text:
                urgency_score += weight
                keywords_matched.append(keyword)

        # Check action keywords (minimal boost)
        for keyword, weight in self.ACTION_KEYWORDS.items():
            if keyword in combined_text:
                urgency_score += weight
                keywords_matched.append(keyword)

        # Check if subject starts with FW: (forward) or RE: (reply)
        if subject.lower().startswith(('fw:', 'fwd:')):
            urgency_score += 0.3
            keywords_matched.append('forwarded')

        # is_urgent: only true if URGENT keywords present (score >= 1.0)
        is_urgent = urgent_score >= 1.0

        return urgency_score, list(set(keywords_matched)), is_urgent

    def _classify_category(
        self,
        subject: str,
        body_text: str,
        urgency_score: float,
        keywords_matched: List[str]
    ) -> MessageCategory:
        """BR-3: Classify message into category.

        Returns:
            MessageCategory based on urgency and content patterns
        """
        combined_text = (subject + " " + body_text).lower()

        # Check for newsletter patterns (highest priority)
        for keyword, _ in self.NEWSLETTER_KEYWORDS.items():
            if keyword in combined_text:
                return MessageCategory.NEWSLETTER

        # Classify based on urgency score and specific keywords
        if urgency_score >= 1.6:
            return MessageCategory.URGENT

        # Check for explicit urgent keywords (even with moderate score)
        for keyword in self.URGENT_KEYWORDS.keys():
            if keyword in combined_text:
                return MessageCategory.URGENT

        # Check for important keywords
        has_important_keyword = any(
            keyword in combined_text for keyword in self.IMPORTANT_KEYWORDS.keys()
        )

        if has_important_keyword and urgency_score >= 0.5:
            return MessageCategory.IMPORTANT

        # Check for follow-up patterns
        has_followup_keyword = any(
            keyword in combined_text for keyword in self.FOLLOWUP_KEYWORDS.keys()
        )

        if has_followup_keyword and urgency_score >= 0.4:
            return MessageCategory.FOLLOWUP

        # Fallback based on score (UPDATE_KEYWORDS don't trigger FOLLOWUP by keyword alone)
        if urgency_score >= 1.0:
            return MessageCategory.IMPORTANT
        elif urgency_score >= 0.4:
            return MessageCategory.FOLLOWUP

        # Default to informational
        return MessageCategory.INFORMATIONAL

    def _calculate_confidence(
        self,
        sender_trust: SenderTrust,
        urgency_score: float,
        category: MessageCategory
    ) -> float:
        """Calculate classification confidence (0.0-1.0).

        Factors:
        - Trusted senders get higher confidence
        - Clear urgency signals increase confidence
        - Flagged senders decrease confidence
        """
        confidence = 0.5  # Base confidence

        # Adjust for sender trust
        if sender_trust == SenderTrust.TRUSTED:
            confidence += 0.2
        elif sender_trust == SenderTrust.UNTRUSTED:
            confidence -= 0.1
        elif sender_trust == SenderTrust.FLAGGED:
            confidence -= 0.3

        # Adjust for urgency clarity
        if urgency_score > 1.5:
            confidence += 0.2  # Clear urgency signals
        elif urgency_score > 1.0:
            confidence += 0.1

        # Cap confidence at 0.95 for UNKNOWN categories (never 100% confident)
        if category == MessageCategory.UNKNOWN:
            confidence = min(0.6, confidence)

        # Ensure confidence is in valid range
        return max(0.0, min(1.0, confidence))


def classify_messages(raw_messages: List, senders: Optional[List[Sender]] = None) -> List[ClassifiedMessage]:
    """Main entry point for message classification.

    Applies deterministic business rules (BR-1, BR-2, BR-3):
    - BR-1: Sender validation (trusted/untrusted/flagged)
    - BR-2: Urgency detection (keyword analysis)
    - BR-3: Category classification

    Args:
        raw_messages: List of RawMessage objects from GmailFetcher
        senders: Optional list of Sender objects for BR-1 validation

    Returns:
        List of ClassifiedMessage objects
    """
    classifier = MessageClassifier(senders)
    return classifier.classify_messages(raw_messages, senders)
