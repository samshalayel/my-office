/**
 * [base-T16] OAuth Initializer
 * Runs on app startup to check for token or initiate consent flow
 * Refs: HITL-1, K-1
 */

import { OAuthService, type OAuthResult } from "./OAuthService";

export interface InitializationState {
  hasToken: boolean;
  needsConsent: boolean;
  error?: string;
}

/**
 * T16 Flow: First run scenario
 * 1. Check if token.json exists (browser: check localStorage)
 * 2. If not: trigger browser consent (HITL-1)
 * 3. After approval: save token with 600 perms (browser: localStorage)
 */
export async function initializeOAuth(): Promise<InitializationState> {
  // Step 1: Check if token exists
  if (OAuthService.hasValidToken()) {
    return {
      hasToken: true,
      needsConsent: false,
    };
  }

  // Step 2: No token - need consent flow (HITL-1)
  return {
    hasToken: false,
    needsConsent: true,
    error: "HITL-1: Browser consent required for first run",
  };
}

/**
 * Handle consent flow completion
 * Called after user approves in browser consent screen
 */
export function handleConsentApproval(authCode: string): OAuthResult {
  // This would exchange authCode for token (requires backend)
  // For now, placeholder indicating backend is needed
  return {
    success: false,
    error:
      "Backend OAuth token exchange endpoint required (not available in browser context)",
  };
}

/**
 * T16 Integration: Check on app startup
 * If no token exists, React component should prompt user for consent
 */
export async function checkOAuthStatus(): Promise<InitializationState> {
  return initializeOAuth();
}
