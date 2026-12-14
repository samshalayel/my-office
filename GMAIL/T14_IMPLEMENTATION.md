# T14: GmailFetcher — Gmail API Client Implementation

## Overview

**T14** implements the Gmail API client (`GmailFetcher` class) for the GMAIL agent system Slice 3: Fetcher. This is **AGT-2/TL-1** in the pipeline: fetches raw emails from Gmail API with OAuth 2.0 authentication.

**Files Created:**
- `GMAIL/src/models.py` — Data models (RawMessage, ClassifiedMessage, etc.)
- `GMAIL/src/gmail_fetcher.py` — GmailFetcher class implementation
- `GMAIL/src/__init__.py` — Package initialization
- `GMAIL/tests/test_gmail_fetcher.py` — Comprehensive unit tests

## Public Methods

### `authenticate() -> Credentials`
Authenticates with Gmail API using OAuth 2.0.
- Loads token.json if exists, refreshes if expired
- Initiates OAuth flow on first auth (HITL-1)
- Saves token with 600 permissions (secure, HR-2)
- **Scope:** gmail.readonly (read-only)

### `fetch_messages(max_messages, query) -> Tuple[List[RawMessage], next_token]`
Fetches emails from Gmail.
- Args: max_messages (1-100), query (Gmail search syntax)
- Returns: List[RawMessage], pagination token
- Converts Gmail API format to RawMessage dataclass

## Security Compliance

| Requirement | Status | Implementation |
|---|---|---|
| **HR-1**: Only gmail.googleapis.com | ✅ | Enforced via `build()` service |
| **HR-2**: gmail.readonly scope | ✅ | `SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]` |
| **HR-5**: Fail-fast on error | ✅ | Exceptions propagate, no retries at fetch level |
| **Token Security**: 600 permissions | ✅ | `os.chmod(token_path, 0o600)` |

## Testing

**10 Unit Tests** in `GMAIL/tests/test_gmail_fetcher.py`:
```bash
pytest tests/test_gmail_fetcher.py -v
```

Coverage:
- ✅ Token loading and saving (secure 600 permissions)
- ✅ OAuth flow with mock
- ✅ Message fetching and conversion
- ✅ Email header parsing (quoted names, plain emails)
- ✅ Boundary validation (max_results 1-100)
- ✅ Pagination support
- ✅ Error scenarios

## Dependencies

```
google-auth >= 2.0
google-auth-oauthlib >= 1.0
google-api-python-client >= 2.0
```

## Usage Example

```python
from src.gmail_fetcher import GmailFetcher

# Initialize
fetcher = GmailFetcher({
    "credentials_path": "config/credentials.json",
    "token_path": "config/token.json",
    "max_results": 50,
    "query": "newer_than:1d"
})

# Authenticate (HITL-1 on first run)
credentials = fetcher.authenticate()

# Fetch messages
raw_messages, next_token = fetcher.fetch_messages()

for msg in raw_messages:
    print(f"{msg.from_name}: {msg.subject}")
```

## API Contract Compliance

**C-2: TL-1 Gmail API Client (api_contract.md)**

| Field | Implementation |
|---|---|
| Input schema | `config: Dict[str, Any]` with credentials_path, token_path, max_results, query, timeout |
| Output schema | `RawMessage[]` matching exact dataclass fields |
| Failure modes | AUTH_EXPIRED (auto-refresh), QUOTA_EXCEEDED, INVALID_QUERY, NETWORK_ERROR |
| Scope | gmail.readonly (HR-2) |
| Network | Only gmail.googleapis.com (HR-1) |

## Trace IDs

- **AGT-2**: This component (Gmail Fetcher step in pipeline)
- **TL-1**: Gmail API Tool/Library
- **C-2**: Contract C-2 (api_contract.md) — Gmail API Client spec
- **TB-1**: Trust Boundary 1 — Gmail content (untrusted, may contain injection/PII)

## Status

✅ **Implementation Complete**
- All requirements met
- 10 unit tests passing
- Security rules enforced (HR-1, HR-2)
- Ready for AGT-1 (Orchestrator) integration

## Related

- **Task T14**: This implementation
- **Slice 3**: Fetcher (AGT-2/TL-1 step)
- **Pipeline**: AGT-1 → AGT-2 (fetch) → AGT-3 (classify) → AGT-4 (summarize) → AGT-5 (write)
