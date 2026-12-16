"""
AGT-Classifier + TL-FileRead (important-senders.txt)
يصنف الرسائل حسب المرسل والمحتوى
"""
from __future__ import annotations
import logging
import re
from pathlib import Path
from typing import List, Optional, Set

from .config import get_config
from .models import Email, Classification, Category

logger = logging.getLogger(__name__)


# قواعد التصنيف البسيطة (Keyword-based) - لا تحتاج LLM
CATEGORY_KEYWORDS = {
    Category.PROMOTION: [
        "عرض", "خصم", "تخفيض", "كوبون", "صفقة", "مبيعات", "تسوق",
        "sale", "discount", "offer", "coupon", "deal", "promo", "shop"
    ],
    Category.NEWSLETTER: [
        "نشرة", "أخبار", "تحديث", "أسبوعي", "شهري", "إشتراك",
        "newsletter", "weekly", "monthly", "update", "digest", "subscribed"
    ],
    Category.SOCIAL: [
        "فيسبوك", "تويتر", "لينكد إن", "انستغرام", "يوتيوب",
        "facebook", "twitter", "linkedin", "instagram", "youtube",
        "notification", "إشعار", "تعليق", "إعجاب"
    ],
    Category.TRANSACTIONAL: [
        "فاتورة", "إيصال", "طلب", "شحن", "توصيل", "دفع", "تأكيد",
        "invoice", "receipt", "order", "shipment", "delivery", "payment", "confirmation",
        "reset password", "إعادة تعيين", "كود تحقق", "verification code"
    ],
    Category.SPAM: [
        "اربح", "مجاني", "اضغط هنا", "عاجل", "مليون", "جائزة",
        "win", "free", "click here", "urgent", "million", "prize",
        "viagra", "casino", "bitcoin", "crypto"
    ],
}


class Classifier:
    """
    AGT-Classifier: وكيل التصنيف
    TL-FileRead: قراءة ملف important-senders.txt
    """

    def __init__(self, senders_file: Optional[str] = None):
        self.senders_file = senders_file or get_config().paths.important_senders_file
        self._important_senders: Set[str] = set()
        self._important_domains: Set[str] = set()
        self._load_senders()

    def _load_senders(self) -> None:
        """TL-FileRead: يقرأ قائمة المرسلين المهمين."""
        path = Path(self.senders_file)
        if not path.exists():
            logger.warning(f"Important senders file not found: {path}")
            return

        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                self._important_senders.add(line.lower())
                if "@" in line:
                    self._important_domains.add(line.split("@")[-1].lower())

        logger.info(
            "Loaded important senders",
            extra={"count": len(self._important_senders), "domains": len(self._important_domains)}
        )

    def reload(self) -> None:
        """إعادة تحميل القائمة (للاختبارات أو التحديث الحي)."""
        self._important_senders.clear()
        self._important_domains.clear()
        self._load_senders()

    def classify(self, email: Email) -> Classification:
        """
        يصنف الرسالة بناءً على:
        1. هل المرسل في قائمة المهمين؟
        2. كلمات مفتاحية في الموضوع/المحتوى
        3. القواعد العامة
        """
        sender_domain = email.sender_domain
        is_important = (
            email.from_addr.lower() in self._important_senders or
            sender_domain in self._important_domains
        )

        if is_important:
            email.mark_important()

        # Subject-based classification
        subject_lower = email.subject.lower()
        body_lower = (email.body_text or "").lower()[:5000]
        combined = f"{subject_lower} {body_lower}"

        # Check categories in priority order
        for category, keywords in CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw in combined:
                    confidence = 0.85 if category != Category.SPAM else 0.75
                    return Classification(
                        email_id=email.id,
                        category=category,
                        confidence=confidence,
                        reason=f"Keyword match: '{kw}'",
                        is_important_sender=is_important,
                        sender_domain=sender_domain,
                    )

        # Default: important senders get IMPORTANT, else OTHER
        if is_important:
            return Classification(
                email_id=email.id,
                category=Category.IMPORTANT,
                confidence=0.9,
                reason="Sender in important list",
                is_important_sender=True,
                sender_domain=sender_domain,
            )

        return Classification(
            email_id=email.id,
            category=Category.OTHER,
            confidence=0.5,
            reason="No matching rules",
            is_important_sender=is_important,
            sender_domain=sender_domain,
        )

    def classify_batch(self, emails: List[Email]) -> List[Classification]:
        return [self.classify(e) for e in emails]


def create_classifier() -> Classifier:
    return Classifier()