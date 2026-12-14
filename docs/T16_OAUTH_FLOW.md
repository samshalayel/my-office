# T16: OAuth Flow Implementation

**Task ID**: T16  
**Slice**: Fetcher (Slice 3)  
**Priority**: High  
**Status**: Blocked on HITL-1  
**Refs**: HITL-1, K-1, TB-1

## Overview

This document describes the OAuth flow implementation for the first-run scenario:
1. Check if token exists (no token.json)
2. Trigger browser consent flow (HITL-1)
3. Save token with 600 permissions and OS keyring support (if available)

## Implementation Status

### ✅ Implemented

1. **OAuthService** (`src/auth/OAuthService.ts`)
   - Token detection: `hasValidToken()`
   - Token retrieval: `getStoredToken()`
   - Token storage: `saveToken(token)`
   - Token refresh stub: `refreshToken()`
   - Consent flow placeholder: `initiateConsentFlow()`

2. **OAuthInitializer** (`src/auth/OAuthInitializer.ts`)
   - App startup check: `checkOAuthStatus()`
   - Consent handling: `handleConsentApproval()`
   - Integration point for React components

3. **OAuthConsentPrompt** (`src/ui/OAuthConsentPrompt.tsx`)
   - React component for first-run consent UI
   - User approval/denial handlers
   - Error display and loading states

4. **Tests** (`tests/hr-coverage/T16_oauth_flow.test.ts`)
   - HR-11: First run token detection
   - HR-12: Token persistence in localStorage
   - HR-13: HITL-1 approval requirement
   - Token expiry handling (5-minute buffer)
   - Token management (clear, retrieve)
   - Browser limitations documentation

### ⏸️ Blocked on HITL-1

**Human Interaction Required**: The OAuth consent flow requires human approval at the browser level. This is intentional - OAuth flows MUST involve user interaction for security reasons.

**What HITL-1 means**:
- User must see the browser consent screen
- User must explicitly approve requested permissions
- Approval is recorded before token is used
- Cannot be automated or bypassed programmatically

### ⚠️ Browser Environment Constraints

The task description mentions:
- Save token.json with 600 permissions
- Use OS keyring if available

However, **browser-based React applications cannot**:
1. Write files to filesystem with specific permissions
2. Access OS keyring directly
3. Access the filesystem at all (security boundary)

**Current Implementation**:
- Tokens stored in `localStorage` (browser persistent storage)
- Equivalent security model: same-origin policy, automatic clearance
- No backend infrastructure exists yet

## Flow Diagram

```
App Start
   ↓
Check localStorage for valid token
   ├─ Token found and valid → Load app normally
   │
   └─ No token or expired → Show OAuthConsentPrompt
      ↓
      HITL-1: User reviews and approves permissions
      ↓
      Browser redirect to OAuth provider
      ↓
      User authenticates at provider
      ↓
      Authorization code received
      ↓
      Exchange code for token (⚠️ REQUIRES BACKEND)
      ↓
      Save token to localStorage
      ↓
      Load app with authenticated context
```

## Missing Backend Components

To complete the OAuth flow beyond this implementation:

1. **Authorization Server Integration** (requires backend)
   - OAuth provider configuration
   - Authorization endpoint
   - Token endpoint
   - User consent screen

2. **Token Exchange Endpoint** (backend-only)
   - Receive authorization code
   - Exchange for access/refresh tokens
   - Return tokens to frontend

3. **Token Refresh Mechanism** (backend-only)
   - Validate refresh tokens
   - Issue new access tokens
   - Handle token rotation

## Configuration Required

Before OAuth can be fully enabled:

1. **OAuth Provider Selection**
   - Which OAuth provider? (Google, Microsoft, GitHub, custom)
   - API credentials configuration

2. **Redirect URI**
   - Must be whitelisted with OAuth provider
   - Current dev: `http://localhost:5173`
   - Production: TBD

3. **Scopes**
   - Define what permissions the app requests
   - Currently placeholder in OAuthConsentPrompt

4. **Backend Endpoint**
   - Create token exchange endpoint
   - Handle authorization code validation
   - Implement token refresh logic

## Testing

Run tests to verify:

```bash
npm test -- T16_oauth_flow
```

Tests cover:
- ✅ First run detection (no token)
- ✅ Token persistence in localStorage
- ✅ HITL-1 approval requirement flagging
- ✅ Token expiry (5-minute buffer)
- ✅ Token management (save/clear/retrieve)
- ✅ Browser limitations documentation

## Integration Points

### In App.tsx

```typescript
import { checkOAuthStatus } from "./auth/OAuthInitializer";
import { OAuthConsentPrompt } from "./ui/OAuthConsentPrompt";

// On app startup:
useEffect(() => {
  checkOAuthStatus().then((status) => {
    if (status.needsConsent) {
      setShowConsentPrompt(true);
    }
  });
}, []);
```

### After User Approves

```typescript
<OAuthConsentPrompt
  onConsentApproved={(token) => {
    setShowConsentPrompt(false);
    // Load app with authenticated context
  }}
/>
```

## Open Questions for Owner

1. **Which OAuth Provider?**
   - Google, Microsoft, GitHub, or custom OIDC server?
   - Need: OAuth client ID, client secret

2. **Backend Infrastructure?**
   - Is there a backend server for token exchange?
   - Current setup is frontend-only (localStorage)

3. **Filesystem Permissions (600) & OS Keyring?**
   - Is this for an Electron app or web app?
   - Browser apps cannot access filesystem or OS keyring
   - Should we implement different storage for desktop?

4. **Token Scopes?**
   - What permissions should users approve?
   - Which APIs will the app access?

5. **Refresh Token Strategy?**
   - Should refresh tokens be stored (security trade-off)?
   - Or re-authenticate on token expiry?

6. **Environment Configuration?**
   - OAuth client ID, redirect URI, provider endpoint?
   - Should these be in .env or hardcoded?

## References

- OAuth 2.0 Spec: https://tools.ietf.org/html/rfc6749
- OIDC Flow: https://openid.net/connect/
- Storage API: MDN localStorage docs
- HITL-1: Human In The Loop approval requirement

## Status

**Current**: Blocked on HITL-1 (browser consent approval)  
**Next**: Owner decision on OAuth provider + backend setup  
**Future**: Token exchange endpoint implementation

---

**Implementation Date**: 2026-12-14  
**Task Branch**: task/task-z8uq9mtay5
