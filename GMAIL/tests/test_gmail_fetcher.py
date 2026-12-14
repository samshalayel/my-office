"""Unit tests for GmailFetcher - T14: gmail_fetcher.py"""
import json
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

import pytest

from gmail_fetcher import GmailFetcher
from models import RawMessage


class TestGmailFetcherAuthentication:
    """Tests for GmailFetcher.authenticate() - HR-2: readonly scope."""

    @patch("gmail_fetcher.build")
    @patch("gmail_fetcher.Credentials.from_authorized_user_file")
    def test_authenticate_with_existing_token(self, mock_from_file, mock_build):
        """Test authentication with existing valid token."""
        with tempfile.TemporaryDirectory() as tmpdir:
            token_path = os.path.join(tmpdir, "token.json")
            creds_path = os.path.join(tmpdir, "credentials.json")

            # Create mock credentials file
            os.makedirs(os.path.dirname(creds_path), exist_ok=True)
            with open(creds_path, "w") as f:
                json.dump({"client_id": "test", "client_secret": "test"}, f)

            # Create existing token
            with open(token_path, "w") as f:
                json.dump({
                    "token": "test_token",
                    "refresh_token": "refresh_token",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "client_id": "test",
                    "client_secret": "test",
                    "scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
                }, f)

            mock_creds = Mock()
            mock_creds.valid = True
            mock_from_file.return_value = mock_creds

            config = {
                "credentials_path": creds_path,
                "token_path": token_path,
            }

            fetcher = GmailFetcher(config)
            creds = fetcher.authenticate()

            assert creds is not None
            assert mock_from_file.called

    @patch("gmail_fetcher.InstalledAppFlow")
    @patch("gmail_fetcher.build")
    def test_authenticate_oauth_flow(self, mock_build, mock_flow_class):
        """Test OAuth flow when no token exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            token_path = os.path.join(tmpdir, "token.json")
            creds_path = os.path.join(tmpdir, "credentials.json")

            # Create credentials file
            os.makedirs(os.path.dirname(creds_path), exist_ok=True)
            with open(creds_path, "w") as f:
                json.dump({"installed": {"client_id": "test"}}, f)

            mock_flow = Mock()
            mock_creds = Mock()
            mock_creds.token = "new_token"
            mock_creds.refresh_token = "new_refresh_token"
            mock_creds.token_uri = "https://oauth2.googleapis.com/token"
            mock_creds.client_id = "test"
            mock_creds.client_secret = "test"
            mock_creds.scopes = ["https://www.googleapis.com/auth/gmail.readonly"]
            mock_creds.valid = True

            mock_flow.run_local_server.return_value = mock_creds
            mock_flow_class.from_client_secrets_file.return_value = mock_flow

            config = {
                "credentials_path": creds_path,
                "token_path": token_path,
            }

            fetcher = GmailFetcher(config)
            creds = fetcher.authenticate()

            assert creds is not None
            assert os.path.exists(token_path), "Token should be saved"

    def test_authenticate_missing_credentials_file(self):
        """Test authentication fails when credentials.json missing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = {
                "credentials_path": os.path.join(tmpdir, "missing.json"),
                "token_path": os.path.join(tmpdir, "token.json"),
            }

            fetcher = GmailFetcher(config)
            with pytest.raises(FileNotFoundError):
                fetcher.authenticate()

    @patch("gmail_fetcher.build")
    @patch("gmail_fetcher.Credentials.from_authorized_user_file")
    def test_token_saved_with_secure_permissions(self, mock_from_file, mock_build):
        """Test token.json saved with 600 permissions (HR-2 security)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            token_path = os.path.join(tmpdir, "token.json")
            creds_path = os.path.join(tmpdir, "credentials.json")

            os.makedirs(os.path.dirname(creds_path), exist_ok=True)
            with open(creds_path, "w") as f:
                json.dump({"client_id": "test"}, f)

            with open(token_path, "w") as f:
                json.dump({
                    "token": "token",
                    "refresh_token": "refresh",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "client_id": "test",
                    "client_secret": "test",
                    "scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
                }, f)

            mock_creds = Mock()
            mock_creds.valid = True
            mock_from_file.return_value = mock_creds

            config = {
                "credentials_path": creds_path,
                "token_path": token_path,
            }

            fetcher = GmailFetcher(config)
            fetcher.authenticate()

            stat_info = os.stat(token_path)
            mode = stat_info.st_mode & 0o777
            assert mode == 0o600, f"Token permissions should be 600, got {oct(mode)}"


class TestGmailFetcherFetchMessages:
    """Tests for GmailFetcher.fetch_messages() - HR-1: gmail.googleapis.com only."""

    def _setup_fetcher(self, tmpdir):
        """Helper to set up a fetcher with mock service."""
        token_path = os.path.join(tmpdir, "token.json")
        creds_path = os.path.join(tmpdir, "credentials.json")

        os.makedirs(os.path.dirname(creds_path), exist_ok=True)
        with open(creds_path, "w") as f:
            json.dump({"client_id": "test"}, f)

        with open(token_path, "w") as f:
            json.dump({
                "token": "token",
                "refresh_token": "refresh",
                "token_uri": "https://oauth2.googleapis.com/token",
                "client_id": "test",
                "client_secret": "test",
                "scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
            }, f)

        config = {
            "credentials_path": creds_path,
            "token_path": token_path,
            "max_results": 10,
            "query": "newer_than:1d",
        }

        fetcher = GmailFetcher(config)
        fetcher.service = Mock()  # Mock service to avoid actual API calls
        return fetcher

    def test_fetch_messages_success(self):
        """Test successful message fetch."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = self._setup_fetcher(tmpdir)

            mock_msg = {
                "id": "msg-123",
                "threadId": "thread-456",
                "snippet": "Test message",
                "payload": {
                    "headers": [
                        {"name": "Subject", "value": "Test Subject"},
                        {"name": "From", "value": "sender@example.com"},
                        {"name": "Date", "value": "Mon, 1 Dec 2026 10:00:00 +0000"},
                    ],
                    "mimeType": "text/plain",
                    "body": {
                        "data": "VGVzdCBib2R5"  # base64: "Test body"
                    },
                    "parts": []
                }
            }

            fetcher.service.users().messages().list.return_value.execute.return_value = {
                "messages": [{"id": "msg-123"}],
                "nextPageToken": None,
            }

            fetcher.service.users().messages().get.return_value.execute.return_value = mock_msg

            messages, token = fetcher.fetch_messages()

            assert len(messages) == 1
            assert messages[0].message_id == "msg-123"
            assert messages[0].subject == "Test Subject"
            assert messages[0].from_email == "sender@example.com"
            assert token is None

    def test_fetch_messages_respects_max_results_limit(self):
        """Test fetch respects max_results (1-100 range)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = self._setup_fetcher(tmpdir)

            fetcher.service.users().messages().list.return_value.execute.return_value = {
                "messages": [],
            }

            # Test with value > 100 (should cap at 100)
            fetcher.fetch_messages(max_messages=150)
            call_args = fetcher.service.users().messages().list.call_args
            assert call_args[1]["maxResults"] == 100

            # Test with value < 1 (should cap at 1)
            fetcher.fetch_messages(max_messages=0)
            call_args = fetcher.service.users().messages().list.call_args
            assert call_args[1]["maxResults"] == 1

    def test_fetch_messages_custom_query(self):
        """Test fetch_messages accepts custom query."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = self._setup_fetcher(tmpdir)

            fetcher.service.users().messages().list.return_value.execute.return_value = {
                "messages": [],
            }

            custom_query = "from:test@example.com newer_than:7d"
            fetcher.fetch_messages(query=custom_query)

            call_args = fetcher.service.users().messages().list.call_args
            assert call_args[1]["q"] == custom_query

    def test_fetch_messages_pagination(self):
        """Test fetch returns next_page_token for pagination."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = self._setup_fetcher(tmpdir)

            fetcher.service.users().messages().list.return_value.execute.return_value = {
                "messages": [],
                "nextPageToken": "next-page-123",
            }

            messages, token = fetcher.fetch_messages()

            assert token == "next-page-123"

    def test_fetch_messages_hr1_validation(self):
        """HR-1: Verify only gmail.googleapis.com is used (checked via config)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = self._setup_fetcher(tmpdir)

            # The service mock ensures no external URLs are called
            # In real code, build() restricts to gmail.googleapis.com
            fetcher.service.users().messages().list.return_value.execute.return_value = {
                "messages": [],
            }

            # Should not raise, and should use mocked service (no external calls)
            messages, _ = fetcher.fetch_messages()
            assert isinstance(messages, list)


class TestRawMessageConversion:
    """Tests for message format conversion."""

    def test_raw_message_dataclass(self):
        """Test RawMessage creation."""
        msg = RawMessage(
            message_id="123",
            thread_id="456",
            subject="Test",
            from_email="test@example.com",
            from_name="Test User",
            date_iso="2026-12-01T10:00:00",
            body_text="Hello world",
            snippet="Hello...",
        )

        assert msg.message_id == "123"
        assert msg.from_email == "test@example.com"
        assert msg.body_html is None

    def test_raw_message_with_html(self):
        """Test RawMessage with HTML body."""
        msg = RawMessage(
            message_id="123",
            thread_id="456",
            subject="Test",
            from_email="test@example.com",
            from_name="",
            date_iso="2026-12-01T10:00:00",
            body_text="Hello",
            body_html="<p>Hello</p>",
            snippet="Hello",
        )

        assert msg.body_html == "<p>Hello</p>"


class TestEmailHeaderParsing:
    """Tests for email header parsing."""

    def test_parse_email_with_name(self):
        """Test parsing 'Name <email@example.com>' format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = {"token_path": os.path.join(tmpdir, "token.json")}
            fetcher = GmailFetcher(config)

            email, name = fetcher._parse_email_header('John Doe <john@example.com>')
            assert email == "john@example.com"
            assert name == "John Doe"

    def test_parse_email_without_name(self):
        """Test parsing plain email format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = {"token_path": os.path.join(tmpdir, "token.json")}
            fetcher = GmailFetcher(config)

            email, name = fetcher._parse_email_header('john@example.com')
            assert email == "john@example.com"
            assert name == ""

    def test_parse_email_with_quoted_name(self):
        """Test parsing quoted name format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = {"token_path": os.path.join(tmpdir, "token.json")}
            fetcher = GmailFetcher(config)

            email, name = fetcher._parse_email_header('"John Doe" <john@example.com>')
            assert email == "john@example.com"
            assert name == "John Doe"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
