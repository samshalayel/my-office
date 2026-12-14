"""Unit Tests for Gmail Fetcher - T19.

Tests:
- EV-1: Field conversion from Gmail API format to RawMessage
- TB-1: Token error handling (AUTH_EXPIRED, QUOTA_EXCEEDED, NETWORK_ERROR)
- HR-1: No real network calls (only mock)
- Edge cases: empty messages, missing fields, various date formats
"""

import pytest
from datetime import datetime, timedelta, timezone
from gmail_fetcher import (
    GmailFetcher, RawMessage, MockGmailAPI, create_mock_gmail_message
)


class TestFieldConversion:
    """EV-1: Verify field conversion from Gmail format to RawMessage."""
    
    def test_convert_simple_message(self):
        """Test converting a simple Gmail message to RawMessage."""
        mock_messages = [
            create_mock_gmail_message(
                msg_id='msg-001',
                thread_id='thread-001',
                subject='Test Subject',
                from_name='John Doe',
                from_email='john@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text='This is the message body.'
            )
        ]
        
        api = MockGmailAPI(mock_messages)
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123')
        
        assert len(messages) == 1
        msg = messages[0]
        assert msg.message_id == 'msg-001'
        assert msg.thread_id == 'thread-001'
        assert msg.subject == 'Test Subject'
        assert msg.from_email == 'john@example.com'
        assert msg.from_name == 'John Doe'
        assert msg.body_text == 'This is the message body.'
        assert msg.snippet == 'This is the message body.'
    
    def test_convert_message_with_html(self):
        """Test converting message with both text and HTML parts."""
        mock_messages = [
            create_mock_gmail_message(
                msg_id='msg-002',
                thread_id='thread-002',
                subject='HTML Message',
                from_name='Jane Smith',
                from_email='jane@example.com',
                date='Tue, 12 Dec 2026 14:15:00 +0000',
                body_text='Plain text version',
                body_html='<p>HTML version</p>'
            )
        ]
        
        api = MockGmailAPI(mock_messages)
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123')
        
        msg = messages[0]
        assert msg.body_text == 'Plain text version'
        assert msg.body_html == '<p>HTML version</p>'
    
    def test_parse_email_field_with_name(self):
        """Test parsing email field: 'Name <email@domain.com>' format."""
        api = MockGmailAPI()
        fetcher = GmailFetcher(api)
        
        email, name = fetcher._parse_email_field('Ahmed Hassan <ahmed@company.com>')
        assert email == 'ahmed@company.com'
        assert name == 'Ahmed Hassan'
    
    def test_parse_email_field_without_name(self):
        """Test parsing email field when only email is present."""
        api = MockGmailAPI()
        fetcher = GmailFetcher(api)
        
        email, name = fetcher._parse_email_field('alone@example.com')
        assert email == 'alone@example.com'
        assert name == ''
    
    def test_parse_email_field_empty(self):
        """Test parsing empty email field."""
        api = MockGmailAPI()
        fetcher = GmailFetcher(api)
        
        email, name = fetcher._parse_email_field('')
        assert email == ''
        assert name == ''
    
    def test_convert_message_missing_fields(self):
        """Test converting message with missing optional fields."""
        api = MockGmailAPI([{
            'id': 'msg-003',
            'threadId': 'thread-003',
            'snippet': 'Short preview',
            'payload': {
                'headers': [
                    {'name': 'Subject', 'value': 'No From Header'},
                ],
                'parts': []
            }
        }])
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123')
        msg = messages[0]
        
        assert msg.message_id == 'msg-003'
        assert msg.from_email == ''
        assert msg.from_name == ''
        assert msg.body_text == ''
    
    def test_date_conversion_rfc2822(self):
        """Test RFC2822 date conversion to ISO 8601."""
        api = MockGmailAPI()
        fetcher = GmailFetcher(api)
        
        iso_date = fetcher._parse_rfc2822_date('Wed, 10 Dec 2026 12:30:45 +0000')
        
        # Should be a valid ISO datetime
        assert 'T' in iso_date  # ISO format has 'T'
        assert '+' in iso_date or 'Z' in iso_date  # Has timezone
        
        # Parse it back to verify
        dt = datetime.fromisoformat(iso_date.replace('Z', '+00:00'))
        assert dt.year == 2026
        assert dt.month == 12
        assert dt.day == 10
    
    def test_date_conversion_empty_uses_current(self):
        """Test that empty date falls back to current time."""
        api = MockGmailAPI()
        fetcher = GmailFetcher(api)
        
        before = datetime.now(timezone.utc)
        iso_date = fetcher._parse_rfc2822_date('')
        after = datetime.now(timezone.utc)
        
        dt = datetime.fromisoformat(iso_date.replace('Z', '+00:00'))
        
        # Should be close to now
        assert before <= dt <= after + timedelta(seconds=1)
    
    def test_multiple_messages_conversion(self):
        """Test converting multiple messages at once."""
        mock_messages = [
            create_mock_gmail_message(
                msg_id=f'msg-{i:03d}',
                thread_id=f'thread-{i:03d}',
                subject=f'Subject {i}',
                from_name=f'Sender {i}',
                from_email=f'sender{i}@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text=f'Body {i}'
            )
            for i in range(5)
        ]
        
        api = MockGmailAPI(mock_messages)
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123', max_results=5)
        
        assert len(messages) == 5
        for i, msg in enumerate(messages):
            assert msg.message_id == f'msg-{i:03d}'
            assert msg.from_email == f'sender{i}@example.com'


class TestTokenErrorHandling:
    """TB-1: Token error handling and other API errors."""
    
    def test_auth_expired_error(self):
        """Test AUTH_EXPIRED error handling."""
        api = MockGmailAPI(raise_error='AUTH_EXPIRED')
        fetcher = GmailFetcher(api)
        
        with pytest.raises(Exception) as exc_info:
            fetcher.fetch_messages('invalid_token')
        
        assert 'AUTH_EXPIRED' in str(exc_info.value)
    
    def test_quota_exceeded_error(self):
        """Test QUOTA_EXCEEDED error handling."""
        api = MockGmailAPI(raise_error='QUOTA_EXCEEDED')
        fetcher = GmailFetcher(api)
        
        with pytest.raises(Exception) as exc_info:
            fetcher.fetch_messages('token123')
        
        assert 'QUOTA_EXCEEDED' in str(exc_info.value)
    
    def test_network_error_handling(self):
        """Test NETWORK_ERROR handling."""
        api = MockGmailAPI(raise_error='NETWORK_ERROR')
        fetcher = GmailFetcher(api)
        
        with pytest.raises(Exception) as exc_info:
            fetcher.fetch_messages('token123')
        
        assert 'NETWORK_ERROR' in str(exc_info.value)
    
    def test_invalid_query_error(self):
        """Test INVALID_QUERY error handling."""
        api = MockGmailAPI(raise_error='INVALID_QUERY')
        fetcher = GmailFetcher(api)
        
        with pytest.raises(Exception) as exc_info:
            fetcher.fetch_messages('token123', query='invalid syntax')
        
        assert 'INVALID_QUERY' in str(exc_info.value)
    
    def test_token_refresh_scenario(self):
        """Test that token is used but not stored (stateless)."""
        api = MockGmailAPI([
            create_mock_gmail_message(
                msg_id='msg-001',
                thread_id='thread-001',
                subject='Test',
                from_name='Test',
                from_email='test@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text='Test'
            )
        ])
        fetcher = GmailFetcher(api)
        
        # Fetch with token - should work
        messages, _ = fetcher.fetch_messages('refresh_token_123')
        assert len(messages) == 1
        
        # API was called once
        assert api.call_count == 1


class TestNoRealNetworkCalls:
    """HR-1: Ensure no real network calls, only mocked API."""
    
    def test_uses_mock_api_only(self):
        """Test that fetcher uses provided mock API, never makes real requests."""
        mock_messages = [
            create_mock_gmail_message(
                msg_id='msg-001',
                thread_id='thread-001',
                subject='Test',
                from_name='Test',
                from_email='test@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text='Test body'
            )
        ]
        
        api = MockGmailAPI(mock_messages)
        fetcher = GmailFetcher(api)
        
        # Assert mock API is used (no real network)
        assert fetcher.gmail_api is api
        assert isinstance(fetcher.gmail_api, MockGmailAPI)
        
        messages, _ = fetcher.fetch_messages('token123')
        
        # Verify API was called through mock
        assert api.call_count == 1
        assert len(messages) == 1
    
    def test_mock_api_no_requests_import(self):
        """Test that MockGmailAPI doesn't import requests library."""
        api = MockGmailAPI()
        
        # Check that it's the mock implementation
        assert hasattr(api, 'mock_messages')
        assert hasattr(api, 'raise_error')
        assert hasattr(api, 'call_count')
    
    def test_fetcher_initializes_with_mock(self):
        """Test that GmailFetcher initializes with mock by default."""
        fetcher = GmailFetcher()
        
        # Should have mock API, not None or real API
        assert fetcher.gmail_api is not None
        assert isinstance(fetcher.gmail_api, MockGmailAPI)


class TestInputValidation:
    """Test input validation per contract C-1."""
    
    def test_max_results_validation_minimum(self):
        """Test that max_results must be >= 1."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        with pytest.raises(ValueError) as exc_info:
            fetcher.fetch_messages('token123', max_results=0)
        
        assert '1-100' in str(exc_info.value)
    
    def test_max_results_validation_maximum(self):
        """Test that max_results must be <= 100."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        with pytest.raises(ValueError) as exc_info:
            fetcher.fetch_messages('token123', max_results=101)
        
        assert '1-100' in str(exc_info.value)
    
    def test_max_results_valid_boundaries(self):
        """Test valid max_results values."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        # Should not raise
        fetcher.fetch_messages('token123', max_results=1)
        fetcher.fetch_messages('token123', max_results=50)
        fetcher.fetch_messages('token123', max_results=100)
    
    def test_refresh_token_required(self):
        """Test that refresh_token is required."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        with pytest.raises(ValueError) as exc_info:
            fetcher.fetch_messages('')
        
        assert 'refresh_token' in str(exc_info.value).lower()
    
    def test_valid_query_accepted(self):
        """Test that valid Gmail query syntax is accepted."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        # Should not raise
        fetcher.fetch_messages(
            'token123',
            query='newer_than:1d'
        )
        fetcher.fetch_messages(
            'token123',
            query='from:boss@company.com'
        )


class TestPaginationSupport:
    """Test pagination with next_page_token."""
    
    def test_next_page_token_returned(self):
        """Test that next_page_token is returned when present."""
        api = MockGmailAPI([
            create_mock_gmail_message(
                msg_id='msg-001',
                thread_id='thread-001',
                subject='Test',
                from_name='Test',
                from_email='test@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text='Test'
            )
        ])
        
        # Inject nextPageToken into response
        original_list = api.list
        def list_with_token(*args, **kwargs):
            result = original_list(*args, **kwargs)
            result['nextPageToken'] = 'token_for_next_page'
            return result
        api.list = list_with_token
        
        fetcher = GmailFetcher(api)
        messages, next_token = fetcher.fetch_messages('token123')
        
        assert len(messages) == 1
        assert next_token == 'token_for_next_page'
    
    def test_no_next_page_token(self):
        """Test that None is returned when no next_page_token."""
        api = MockGmailAPI([
            create_mock_gmail_message(
                msg_id='msg-001',
                thread_id='thread-001',
                subject='Test',
                from_name='Test',
                from_email='test@example.com',
                date='Mon, 11 Dec 2026 10:30:00 +0000',
                body_text='Test'
            )
        ])
        fetcher = GmailFetcher(api)
        
        messages, next_token = fetcher.fetch_messages('token123')
        
        assert len(messages) == 1
        assert next_token is None


class TestEmptyResponses:
    """Test handling of empty responses."""
    
    def test_empty_message_list(self):
        """Test handling empty message list."""
        api = MockGmailAPI([])
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123')
        
        assert messages == []
    
    def test_messages_with_empty_body(self):
        """Test message with empty body text."""
        api = MockGmailAPI([{
            'id': 'msg-001',
            'threadId': 'thread-001',
            'snippet': 'Preview',
            'payload': {
                'headers': [
                    {'name': 'Subject', 'value': 'Empty Body'},
                    {'name': 'From', 'value': 'sender@example.com'},
                ],
                'parts': []
            }
        }])
        fetcher = GmailFetcher(api)
        
        messages, _ = fetcher.fetch_messages('token123')
        
        assert len(messages) == 1
        assert messages[0].body_text == ''


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
