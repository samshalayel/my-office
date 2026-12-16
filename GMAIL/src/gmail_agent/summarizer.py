"""
AGT-Summarizer + TL-OllamaChat
يلخص الرسائل باستخدام Ollama محلياً مع تشييد (chunking) للتحقق من الطول < 400 كلمة
"""
from __future__ import annotations
import logging
import re
import time
from typing import List, Optional

import httpx

from .config import get_config
from .models import (
    Email, Classification, Summary, OllamaConfig, Chunk,
    SummarizationResult, LimitsConfig
)
from .logging_conf import get_request_id

logger = logging.getLogger(__name__)


# برومبت التلخيص (مُحسّن للعربية، ≤ 400 كلمة)
SUMMARIZATION_PROMPT = """أنت مساعد يلخص رسائل البريد الإلكتروني بالعربية باختصار شديد.

قواعد صارمة:
1. الملخص ≤ 400 كلمة بالضبط (عد الكلمات قبل الإجابة)
2. ركز على: المعلومة الأساسية، أي إجراء مطلوب، مواعيد، أرقام، أسماء
3. تجاهل: التحيات، التواقيع، النصوص القانونية، الإعلانات، التكرار
4. اكنب بنقاط (bullets) إن أمكن
5. لا تضف رأيك أو معلومات خارج الرسالة

الرسالة:
---
{email_content}
---

الملخص (≤ 400 كلمة):"""


class OllamaClient:
    """TL-OllamaChat: عميل Ollama المحلي مع مهلة وسقف توكنز."""

    def __init__(self, config: Optional[OllamaConfig] = None, limits: Optional[LimitsConfig] = None):
        self.config = config or get_config().ollama
        self.limits = limits or get_config().limits
        self._client = httpx.AsyncClient(timeout=self.config.timeout_sec)

    async def chat(self, prompt: str) -> str:
        request_id = get_request_id()
        payload = {
            "model": self.config.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": self.config.max_tokens,
                "temperature": self.config.temperature,
            }
        }

        logger.info(
            "Calling Ollama",
            extra={"model": self.config.model, "prompt_len": len(prompt), "request_id": request_id}
        )

        try:
            response = await self._client.post(
                f"{self.config.host}/api/generate",
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            result = data.get("response", "").strip()

            logger.info(
                "Ollama response",
                extra={"response_len": len(result), "request_id": request_id}
            )
            return result

        except httpx.TimeoutException:
            raise TimeoutError(f"Ollama timeout after {self.config.timeout_sec}s")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Ollama HTTP error: {e.response.status_code}")
        except Exception as e:
            raise RuntimeError(f"Ollama error: {e}")

    async def close(self):
        await self._client.aclose()


class Summarizer:
    """
    AGT-Summarizer: وكيل التلخيص
    - يقرأ البرومبت من ملف (prompt versioning)
    - يشيّد النصوص الطويلة (chunking)
    - يتحقق من الطول ≤ 400 كلمة
    - يستخدم TL-OllamaChat
    """

    def __init__(
        self,
        ollama_config: Optional[OllamaConfig] = None,
        limits: Optional[LimitsConfig] = None
    ):
        self.ollama_config = ollama_config or get_config().ollama
        self.limits = limits or get_config().limits
        self._client: Optional[OllamaClient] = None

    @property
    def client(self) -> OllamaClient:
        if self._client is None:
            self._client = OllamaClient(self.ollama_config, self.limits)
        return self._client

    def _chunk_text(self, text: str, max_chars: Optional[int] = None) -> List[Chunk]:
        """يشيّد النص لقطع قابلة للمعالجة."""
        max_chars = max_chars or self.limits.max_body_chars_for_llm
        if len(text) <= max_chars:
            return [Chunk(text=text, start_char=0, end_char=len(text))]

        chunks = []
        # Split by paragraphs first
        paragraphs = text.split("

")
        current = ""
        start = 0

        for para in paragraphs:
            if len(current) + len(para) + 2 <= max_chars:
                if current:
                    current += "

"
                current += para
            else:
                if current:
                    chunks.append(Chunk(text=current, start_char=start, end_char=start + len(current)))
                    start += len(current)
                current = para
                # If single paragraph too long, hard split
                while len(current) > max_chars:
                    chunks.append(Chunk(text=current[:max_chars], start_char=start, end_char=start + max_chars))
                    current = current[max_chars:]
                    start += max_chars

        if current:
            chunks.append(Chunk(text=current, start_char=start, end_char=start + len(current)))

        return chunks

    def _build_prompt(self, email: Email, classification: Classification) -> str:
        """يبني البرومبت مع سياق التصنيف."""
        content_parts = []
        content_parts.append(f"الموضوع: {email.subject}")
        content_parts.append(f"المرسل: {email.from_addr}")
        content_parts.append(f"التصنيف: {classification.category.value}")
        if email.body_text:
            content_parts.append(f"المحتوى:
{email.body_text}")
        elif email.body_html:
            # Strip HTML tags roughly
            text = re.sub(r"<[^>]+>", "", email.body_html)
            text = re.sub(r"\s+", " ", text)
            content_parts.append(f"المحتوى:
{text}")

        return SUMMARIZATION_PROMPT.format(email_content="

".join(content_parts))

    def _validate_summary(self, summary_text: str, max_words: int = 400) -> tuple[bool, str]:
        """يتحقق من طول الملخص."""
        words = summary_text.split()
        if len(words) <= max_words:
            return True, summary_text
        # Truncate to max_words
        truncated = " ".join(words[:max_words])
        return False, truncated + "…"

    async def summarize(self, email: Email, classification: Classification) -> SummarizationResult:
        request_id = get_request_id()
        chunks = self._chunk_text(email.body_text or email.body_html or "")
        total_tokens = 0
        summaries = []

        logger.info(
            "Starting summarization",
            extra={"email_id": email.id, "chunks": len(chunks), "request_id": request_id}
        )

        try:
            for i, chunk in enumerate(chunks):
                prompt = self._build_prompt(email, classification)
                # For chunks, modify prompt
                if len(chunks) > 1:
                    prompt = prompt.replace(
                        "الرسالة:",
                        f"الرسالة (جزء {i+1}/{len(chunks)}):"
                    ).replace(
                        "الملخص (≤ 400 كلمة):",
                        f"ملخص هذا الجزء (≤ 200 كلمة):"
                    )

                result = await self.client.chat(prompt)
                total_tokens += len(result.split())  # rough estimate
                summaries.append(result)

            # Combine summaries
            if len(summaries) == 1:
                final_summary = summaries[0]
            else:
                # Re-summarize combined
                combined = "

".join(summaries)
                combine_prompt = f"""لخص الملخصات التالية في ملخص موحد ≤ 400 كلمة:

{combined}

الملخص الموحد:"""
                final_summary = await self.client.chat(combine_prompt)
                total_tokens += len(final_summary.split())

            # Validate length
            valid, final_summary = self._validate_summary(final_summary, self.limits.max_summary_chars)

            summary_obj = Summary(
                email_id=email.id,
                category=classification.category,
                summary_text=final_summary,
                key_points=self._extract_key_points(final_summary),
                action_items=self._extract_action_items(final_summary),
            )

            logger.info(
                "Summarization complete",
                extra={
                    "email_id": email.id,
                    "word_count": summary_obj.word_count,
                    "tokens_est": total_tokens,
                    "valid_length": valid,
                    "request_id": request_id
                }
            )

            return SummarizationResult(
                email_id=email.id,
                summary=summary_obj,
                chunks_processed=len(chunks),
                tokens_used=total_tokens,
            )

        except Exception as e:
            logger.error(
                "Summarization failed",
                extra={"email_id": email.id, "error": str(e), "request_id": request_id}
            )
            return SummarizationResult(
                email_id=email.id,
                error=str(e),
                chunks_processed=len(chunks),
            )

    def _extract_key_points(self, text: str) -> List[str]:
        """يستخرج النقاط الرئيسية من الملخص."""
        points = []
        for line in text.split("
"):
            line = line.strip()
            if line.startswith(("-", "•", "*", "·")):
                points.append(line[1:].strip())
            elif re.match(r"^\d+\.", line):
                points.append(line.split(".", 1)[1].strip())
        return points[:5]

    def _extract_action_items(self, text: str) -> List[str]:
        """يستخرج إجراءات مطلوبة."""
        actions = []
        action_keywords = ["يجب", "يلزم", "مطلوب", "يرجى", " cần", "need to", "must", "required", "please"]
        for line in text.split("
"):
            line_lower = line.lower()
            if any(kw in line_lower for kw in action_keywords):
                actions.append(line.strip())
        return actions[:5]

    async def close(self):
        if self._client:
            await self._client.close()


def create_summarizer() -> Summarizer:
    return Summarizer()