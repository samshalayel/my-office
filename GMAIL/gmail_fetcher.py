"""Gmail Fetcher - TL-1 Gmail API Client with mocking support."""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime, timezone
import re

# Mock Gmail API for testing (DEC-6: plain Python, no frameworks)
class MockGmailAPI:
    """Mock Gmail API client for testing - no real network calls."""
    
    def __init__(self, mock_messages: Optional[List] = None, raise_error: Optional[str] = None):
        self.mock_messages = mock_messages or []
        self.raise_error = raise_error
        self.call_count = 0
        
    def list(self, userId: str, q: str = None, maxResults: int = 50, pageToken: str = None):
        """Mock Gmail list API."""
        self.call_count += 1
        
        # Simulate errors
        if self.raise_error == 'AUTH_EXPIRED':
            raise Exception('Invalid Credentials')
        elif self.raise_error == 'QUOTA_EXCEEDED':
            raise Exception('Rate Limit Exceeded')
        elif self.raise_error == 'NETWORK_ERROR':
            raise Exception('Connection failed')
        elif self.raise_error == 'INVALID_QUERY':
            raise Exception('Invalid query')
            
        return {'messages': self.mock_messages}
    
    def get(self, userId: str, id: str, format: str = 'full'):
        """Mock Gmail get API."""
        # Find message by ID
        for msg in self.mock_messages:
            if msg.get('id') == id:
                return msg
        raise Exception('Message not found')


@dataclass
class RawMessage:
    """Raw message from Gmail - exactly as per S2 contract."""
    message_id: str
    thread_id: str
    subject: str
    from_email: str
    from_name: str
    date_iso: str           # ISO 8601
    body_text: str          # Plain text (preferred)
    body_html: Optional[str] = None  # HTML if present
    snippet: str = ""       # Gmail snippet/preview
    

class GmailFetcher:
    """Gmail API Client - TL-1 from contract."""
    
    def __init__(self, gmail_api=None):
        """Initialize fetcher with optional mock API."""
        self.gmail_api = gmail_api or MockGmailAPI()
        
    def fetch_messages(self, 
                      refresh_token: str, 
                      max_results: int = 50, 
                      query: str = 'newer_than:1d') -> tuple[List[RawMessage], Optional[str]]:
        """
        Fetch and convert Gmail messages to RawMessage format.
        
        Returns: (messages, next_page_token)
        Constraints from C-1:
        - max_results: 1-100
        - query: Gmail search syntax
        - Raises: AUTH_EXPIRED, QUOTA_EXCEEDED, NETWORK_ERROR, INVALID_QUERY
        """
        # Validate inputs
        if not (1 <= max_results <= 100):
            raise ValueError('max_results must be 1-100')
        if not refresh_token:
            raise ValueError('refresh_token is required')
            
        # Assert no real network (HR-1)
        assert self.gmail_api is not None, "Gmail API not configured"
        
        try:
            # List messages
            result = self.gmail_api.list(
                userId='me',
                q=query,
                maxResults=max_results
            )
            
            # Convert to RawMessage
            raw_messages = []
            for msg in result.get('messages', []):
                raw_msg = self._convert_message(msg)
                raw_messages.append(raw_msg)
                
            next_page_token = result.get('nextPageToken')
            return raw_messages, next_page_token
            
        except Exception as e:
            # Map errors per contract
            error_msg = str(e).lower()
            if 'invalid credentials' in error_msg:
                raise Exception('AUTH_EXPIRED')
            elif 'rate limit' in error_msg:
                raise Exception('QUOTA_EXCEEDED')
            elif 'connection' in error_msg:
                raise Exception('NETWORK_ERROR')
            elif 'invalid query' in error_msg:
                raise Exception('INVALID_QUERY')
            raise
    
    def _convert_message(self, gmail_message: dict) -> RawMessage:
        """Convert Gmail message format to RawMessage.
        
        This handles field conversion as per TB-1 (trace requirement).
        """
        payload = gmail_message.get('payload', {})
        headers = payload.get('headers', [])
        
        # Extract headers
        header_dict = {}
        for h in headers:
            header_dict[h['name']] = h['value']
        
        # Extract from name and email
        from_field = header_dict.get('From', '')
        from_email, from_name = self._parse_email_field(from_field)
        
        # Extract body (prefer text/plain)
        body_text = ""
        body_html = None
        
        if 'parts' in payload:
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')
                if mime_type == 'text/plain':
                    body_text = part.get('body', {}).get('data', '')
                elif mime_type == 'text/html':
                    body_html = part.get('body', {}).get('data', '')
        else:
            body_text = payload.get('body', {}).get('data', '')
        
        # Parse date
        date_str = header_dict.get('Date', '')
        date_iso = self._parse_rfc2822_date(date_str)
        
        return RawMessage(
            message_id=gmail_message.get('id', ''),
            thread_id=gmail_message.get('threadId', ''),
            subject=header_dict.get('Subject', ''),
            from_email=from_email,
            from_name=from_name,
            date_iso=date_iso,
            body_text=body_text,
            body_html=body_html,
            snippet=gmail_message.get('snippet', '')
        )
    
    def _parse_email_field(self, email_field: str) -> tuple[str, str]:
        """Parse 'Name <email@domain.com>' format."""
        if not email_field:
            return '', ''
        
        # Try to extract name and email
        match = re.match(r'(.+?)\s*<(.+?)>', email_field)
        if match:
            return match.group(2).strip(), match.group(1).strip()
        
        # If no angle brackets, assume it's email
        return email_field.strip(), ''
    
    def _parse_rfc2822_date(self, date_str: str) -> str:
        """Convert RFC2822 date to ISO 8601."""
        if not date_str:
            return datetime.now(timezone.utc).isoformat()
        
        try:
            # Try parsing common RFC2822 format
            # Example: "Fri, 12 Dec 2026 18:30:00 +0000"
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(date_str)
            return dt.isoformat()
        except:
            # Fallback: return current time
            return datetime.now(timezone.utc).isoformat()


def create_mock_gmail_message(
    msg_id: str,
    thread_id: str,
    subject: str,
    from_name: str,
    from_email: str,
    date: str,
    body_text: str,
    body_html: str = None,
    snippet: str = None
) -> dict:
    """Helper to create mock Gmail message in API format."""
    return {
        'id': msg_id,
        'threadId': thread_id,
        'snippet': snippet or body_text[:100],
        'payload': {
            'headers': [
                {'name': 'Subject', 'value': subject},
                {'name': 'From', 'value': f'{from_name} <{from_email}>'},
                {'name': 'Date', 'value': date},
            ],
            'parts': [
                {
                    'mimeType': 'text/plain',
                    'body': {'data': body_text}
                }
            ] + ([{
                'mimeType': 'text/html',
                'body': {'data': body_html}
            }] if body_html else [])
        }
    }
