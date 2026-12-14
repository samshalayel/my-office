"""Gmail API client for fetching email messages - AGT-2/TL-1."""
import os
import json
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.exceptions import RefreshError
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    raise ImportError(
        "Required Google Auth libraries not installed. "
        "Install: google-auth, google-auth-oauthlib, google-api-python-client"
    )

from models import RawMessage


class GmailFetcher:
    """Fetches emails from Gmail API with OAuth authentication.

    HR-1: Only makes HTTPS calls to gmail.googleapis.com
    HR-2: Uses gmail.readonly scope (read-only access)
    """

    SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

    def __init__(self, config: Dict[str, Any]):
        """Initialize GmailFetcher with configuration.

        Args:
            config: Configuration dict with keys:
                - credentials_path: Path to credentials.json (default: config/credentials.json)
                - token_path: Path to token.json (default: config/token.json)
                - max_results: Max messages per API call (default: 50, range 1-100)
                - query: Gmail search query (default: 'newer_than:1d')
                - timeout: Request timeout in seconds (default: 30)
        """
        self.config = config
        self.credentials_path = config.get("credentials_path", "config/credentials.json")
        self.token_path = config.get("token_path", "config/token.json")
        self.max_results = min(100, max(1, config.get("max_results", 50)))
        self.query = config.get("query", "newer_than:1d")
        self.timeout = config.get("timeout", 30)
        self.service = None
        self.credentials = None

    def authenticate(self) -> Optional[Credentials]:
        """Authenticate with Gmail API and return Credentials.

        Loads token.json if exists, otherwise initiates OAuth flow.
        Automatically refreshes token if expired.

        Returns:
            Credentials object or None if auth fails

        Raises:
            FileNotFoundError: If credentials.json not found
            RefreshError: If token refresh fails (non-recoverable)
        """
        # Try to load existing token
        if os.path.exists(self.token_path):
            self.credentials = Credentials.from_authorized_user_file(
                self.token_path, self.SCOPES
            )

        # If no valid credentials, run OAuth flow
        if not self.credentials or not self.credentials.valid:
            if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                try:
                    self.credentials.refresh(Request())
                except RefreshError as e:
                    # Token refresh failed - return error info for AGT-1 to handle
                    raise RefreshError(f"AUTH_EXPIRED: {str(e)}")
            else:
                # First time - need credentials.json
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"credentials.json not found at {self.credentials_path}. "
                        "Get it from Google Cloud Console and place it there."
                    )

                # Run OAuth flow (requires user interaction - HITL-1)
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES
                )
                self.credentials = flow.run_local_server(port=0)

        # Save token for next time
        self._save_token()

        # Build Gmail service (HR-1: only gmail.googleapis.com)
        self.service = build("gmail", "v1", credentials=self.credentials, cache_discovery=False)

        return self.credentials

    def _save_token(self) -> None:
        """Save credentials to token.json for reuse."""
        if self.credentials:
            token_data = {
                "token": self.credentials.token,
                "refresh_token": self.credentials.refresh_token,
                "token_uri": self.credentials.token_uri,
                "client_id": self.credentials.client_id,
                "client_secret": self.credentials.client_secret,
                "scopes": self.credentials.scopes,
                "type": "authorized_user",
            }
            os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
            with open(self.token_path, "w") as f:
                json.dump(token_data, f)
            # Secure permissions: 600 (rw-------)
            os.chmod(self.token_path, 0o600)

    def fetch_messages(
        self,
        max_messages: Optional[int] = None,
        query: Optional[str] = None,
    ) -> tuple[List[RawMessage], Optional[str]]:
        """Fetch messages from Gmail API.

        Args:
            max_messages: Override config max_results (1-100)
            query: Override config query (Gmail search syntax)

        Returns:
            Tuple of (List[RawMessage], next_page_token)

        Raises:
            ValueError: If service not authenticated
            HttpError: If Gmail API call fails
        """
        if not self.service:
            self.authenticate()

        if not self.service:
            raise ValueError("Failed to authenticate with Gmail API")

        max_results = min(100, max(1, max_messages or self.max_results))
        search_query = query or self.query

        # Validate query format (basic check)
        if not isinstance(search_query, str):
            raise ValueError(f"Query must be string, got {type(search_query)}")

        try:
            # List messages (HR-1: restricted to gmail.googleapis.com by service)
            results = self.service.users().messages().list(
                userId="me",
                q=search_query,
                maxResults=max_results,
            ).execute(timeout=self.timeout)

            messages = results.get("messages", [])
            next_page_token = results.get("nextPageToken")

            raw_messages = []
            for msg_data in messages:
                try:
                    raw_msg = self._convert_message(msg_data["id"])
                    if raw_msg:
                        raw_messages.append(raw_msg)
                except Exception as e:
                    # Log but don't fail entire fetch on single message error
                    print(f"Warning: Failed to fetch message {msg_data['id']}: {e}")
                    continue

            return raw_messages, next_page_token

        except HttpError as e:
            error_msg = str(e)
            if "quotaExceeded" in error_msg or "dailyLimitExceeded" in error_msg:
                raise HttpError("QUOTA_EXCEEDED", error_msg)
            elif "invalid" in error_msg.lower():
                raise HttpError("INVALID_QUERY", f"Invalid query: {search_query}")
            elif "unauthorized" in error_msg.lower():
                raise HttpError("AUTH_EXPIRED", "OAuth token expired or revoked")
            else:
                raise HttpError("NETWORK_ERROR", error_msg)

    def _convert_message(self, message_id: str) -> Optional[RawMessage]:
        """Convert Gmail API message to RawMessage.

        Args:
            message_id: Gmail message ID

        Returns:
            RawMessage or None if conversion fails
        """
        try:
            msg = self.service.users().messages().get(
                userId="me",
                id=message_id,
                format="full",
            ).execute(timeout=self.timeout)

            headers = msg["payload"].get("headers", [])
            headers_dict = {h["name"]: h["value"] for h in headers}

            # Extract text body
            body_text = self._extract_body(msg["payload"])
            body_html = self._extract_body(msg["payload"], mime_type="text/html")
            snippet = msg.get("snippet", "")

            # Parse date
            date_str = headers_dict.get("Date", "")
            date_iso = self._parse_rfc2822_date(date_str)

            # Extract sender
            from_header = headers_dict.get("From", "")
            from_email, from_name = self._parse_email_header(from_header)

            return RawMessage(
                message_id=message_id,
                thread_id=msg.get("threadId", ""),
                subject=headers_dict.get("Subject", "(no subject)"),
                from_email=from_email,
                from_name=from_name,
                date_iso=date_iso,
                body_text=body_text,
                body_html=body_html,
                snippet=snippet,
            )

        except Exception as e:
            print(f"Error converting message {message_id}: {e}")
            return None

    def _extract_body(
        self,
        payload: Dict[str, Any],
        mime_type: str = "text/plain"
    ) -> str:
        """Extract body text from Gmail message payload.

        Args:
            payload: Gmail message payload
            mime_type: MIME type to extract ('text/plain' or 'text/html')

        Returns:
            Extracted body text or empty string
        """
        if mime_type in payload.get("mimeType", ""):
            if "data" in payload.get("body", {}):
                body_data = payload["body"]["data"]
                try:
                    return base64.urlsafe_b64decode(body_data).decode("utf-8")
                except Exception:
                    return ""

        # Check parts (multipart message)
        for part in payload.get("parts", []):
            if mime_type in part.get("mimeType", ""):
                if "data" in part.get("body", {}):
                    body_data = part["body"]["data"]
                    try:
                        return base64.urlsafe_b64decode(body_data).decode("utf-8")
                    except Exception:
                        continue

        return ""

    def _parse_email_header(self, header: str) -> tuple[str, str]:
        """Parse email header to extract address and name.

        Args:
            header: Email header (e.g., "John Doe <john@example.com>")

        Returns:
            Tuple of (email_address, display_name)
        """
        if "<" in header and ">" in header:
            name = header[:header.index("<")].strip().strip('"')
            email = header[header.index("<") + 1:header.index(">")].strip()
            return email, name
        return header.strip(), ""

    def _parse_rfc2822_date(self, date_str: str) -> str:
        """Convert RFC 2822 date to ISO 8601 format.

        Args:
            date_str: Date in RFC 2822 format

        Returns:
            ISO 8601 date string or current time if parsing fails
        """
        try:
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(date_str)
            return dt.isoformat()
        except (TypeError, ValueError):
            # Fallback to current time if parsing fails
            return datetime.utcnow().isoformat() + "Z"
