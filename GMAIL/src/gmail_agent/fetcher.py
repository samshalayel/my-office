"""
AGT-Fetcher + TL-GmailFetch + TB-GmailRaw
يجلب الرسائل من Gmail API ويحولها لنموذج Email النظيف
"""
from __future__ import annotations
import base64
import logging
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2.credentials import Credentials

from .config import get_config
from .models import Email, EmailSource, GmailConfig
from .logging_conf import get_request_id

logger = logging.getLogger(__name__)


class GmailFetchError(Exception):
    """Gmail API fetch error."""
    pass


class Fetcher:
    """
    AGT-Fetcher: وكيل الجلب
    TL-GmailFetch: أداة استدعاء Gmail API
    TB-GmailRaw: محتوى غير موثوق من Gmail
    """

    def __init__(self, gmail_config: Optional[GmailConfig] = None):
        self.config = gmail_config or get_config().gmail
        self._service = None

    def _get_service(self):
        if self._service is None:
            creds_path = Path(self.config.token_file)
            if not creds_path.exists():
                raise GmailFetchError(
                    f"Token file not found: {creds_path}. Run OAuth flow first."
                )
            creds = Credentials.from_authorized_user_file(
                str(creds_path), self.config.scopes
            )
            self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        return self._service

    def fetch_emails(
        self,
        query: Optional[str] = None,
        max_results: Optional[int] = None,
        since_date: Optional[str] = None
    ) -> List[Email]:
        """
        يجلب الرسائل ويحولها لنموذج Email النظيف.
        المحتوى الخام (EmailSource) يُعامل كبيانات غير موثوقة (TB-GmailRaw).
        """
        request_id = get_request_id()
        svc = self._get_service()

        q = query or self.config.query
        if since_date:
            q = f"{q} after:{since_date}"

        max_res = max_results or self.config.max_results_per_query

        logger.info(
            "Fetching emails",
            extra={"query": q, "max_results": max_res, "request_id": request_id}
        )

        try:
            # List messages
            response = svc.users().messages().list(
                userId="me", q=q, maxResults=max_res
            ).execute()

            messages = response.get("messages", [])
            logger.info(
                "Messages listed",
                extra={"count": len(messages), "request_id": request_id}
            )

            emails = []
            for msg_ref in messages:
                try:
                    email = self._fetch_single(svc, msg_ref["id"])
                    if email:
                        emails.append(email)
                except Exception as e:
                    logger.warning(
                        "Failed to fetch single message",
                        extra={"msg_id": msg_ref["id"], "error": str(e), "request_id": request_id}
                    )
                    continue

            logger.info(
                "Fetch complete",
                extra={"fetched": len(emails), "request_id": request_id}
            )
            return emails

        except HttpError as e:
            logger.error(
                "Gmail API error",
                extra={"error": str(e), "status": e.resp.status, "request_id": request_id}
            )
            raise GmailFetchError(f"Gmail API error: {e}") from e

    def _fetch_single(self, service, msg_id: str) -> Optional[Email]:
        """يجلب رسالة واحدة ويحولها."""
        msg = service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()

        # Raw source - TB-GmailRaw (untrusted)
        source = EmailSource(
            id=msg["id"],
            thread_id=msg["threadId"],
            label_ids=msg.get("labelIds", []),
            snippet=msg.get("snippet", ""),
            payload=msg.get("payload", {}),
            internal_date=msg.get("internalDate"),
        )

        # Parse to clean Email
        return self._parse_email(source)

    def _parse_email(self, source: EmailSource) -> Email:
        """يحول EmailSource (غير موثوق) إلى Email نظيف."""
        payload = source.payload
        headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}

        # Extract body
        body_text, body_html = self._extract_body(payload)

        # Parse date
        date_str = headers.get("date") or source.internal_date
        parsed_date = None
        if date_str:
            try:
                if date_str.isdigit():
                    parsed_date = datetime.fromtimestamp(int(date_str) / 1000)
                else:
                    parsed_date = parsedate_to_datetime(date_str)
            except Exception:
                parsed_date = datetime.utcnow()
        else:
            parsed_date = datetime.utcnow()

        return Email(
            id=source.id,
            thread_id=source.thread_id,
            from_addr=headers.get("from", ""),
            to_addrs=self._parse_addresses(headers.get("to", "")),
            cc_addrs=self._parse_addresses(headers.get("cc", "")),
            subject=headers.get("subject", "(بدون موضوع)"),
            date=parsed_date,
            body_text=body_text,
            body_html=body_html,
            labels=source.label_ids,
            snippet=source.snippet,
            size_estimate=len(body_text) + len(body_html),
        )

    def _extract_body(self, payload: Dict[str, Any]) -> tuple[str, str]:
        """يستخرج النص و HTML من payload."""
        text_parts = []
        html_parts = []

        def walk(part):
            mime = part.get("mimeType", "")
            data = part.get("body", {}).get("data")
            if data:
                decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                if mime == "text/plain":
                    text_parts.append(decoded)
                elif mime == "text/html":
                    html_parts.append(decoded)
            for sub in part.get("parts", []):
                walk(sub)

        walk(payload)
        return "
".join(text_parts), "
".join(html_parts)

    def _parse_addresses(self, addr_str: str) -> List[str]:
        if not addr_str:
            return []
        # Simple parsing - could be improved
        import re
        return [a.strip() for a in re.split(r",\s*", addr_str) if a.strip()]


def create_fetcher() -> Fetcher:
    return Fetcher()