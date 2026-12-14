/**
 * [base-T16] OAuth Flow Service
 * Handles browser consent flow and token management
 * Refs: HITL-1, K-1, TB-1
 */

export interface OAuthToken {
  accessToken: string;
  refreshToken?: string;
  expiresAt: number;
  scope: string[];
}

export interface OAuthResult {
  success: boolean;
  token?: OAuthToken;
  error?: string;
}

export class OAuthService {
  private static readonly TOKEN_STORAGE_KEY = "oauth_token";
  private static readonly TOKEN_EXPIRY_BUFFER_MS = 5 * 60 * 1000; // 5 min buffer

  /**
   * Check if a valid OAuth token exists
   */
  static hasValidToken(): boolean {
    try {
      const token = this.getStoredToken();
      if (!token) return false;

      const now = Date.now();
      return token.expiresAt > now + this.TOKEN_EXPIRY_BUFFER_MS;
    } catch {
      return false;
    }
  }

  /**
   * Get the stored token from localStorage
   */
  static getStoredToken(): OAuthToken | null {
    try {
      const stored = localStorage.getItem(this.TOKEN_STORAGE_KEY);
      if (!stored) return null;
      return JSON.parse(stored);
    } catch {
      return null;
    }
  }

  /**
   * Initiate OAuth consent flow in browser
   * HITL-1: This requires human interaction - user must approve in consent screen
   * Browser-only: Cannot write to filesystem with 600 perms or access OS keyring
   */
  static async initiateConsentFlow(): Promise<OAuthResult> {
    try {
      // HITL-1: Browser consent flow placeholder
      // In a real OAuth implementation, this would:
      // 1. Redirect to authorization server
      // 2. User approves requested scopes
      // 3. Receives authorization code
      // 4. Exchange code for token (requires backend)

      // For now, return error indicating HITL-1 approval needed
      return {
        success: false,
        error:
          "HITL-1: OAuth consent flow requires human approval. User must accept browser consent screen.",
      };
    } catch (error) {
      return {
        success: false,
        error: `OAuth flow failed: ${error instanceof Error ? error.message : "Unknown error"}`,
      };
    }
  }

  /**
   * Save token to storage (browser localStorage only)
   * Note: Browser environment cannot:
   * - Write files to filesystem
   * - Set file permissions (600)
   * - Access OS keyring directly
   */
  static saveToken(token: OAuthToken): OAuthResult {
    try {
      localStorage.setItem(this.TOKEN_STORAGE_KEY, JSON.stringify(token));
      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: `Failed to save token: ${error instanceof Error ? error.message : "Storage full"}`,
      };
    }
  }

  /**
   * Clear stored token
   */
  static clearToken(): void {
    localStorage.removeItem(this.TOKEN_STORAGE_KEY);
  }

  /**
   * Refresh token if expired
   * Requires backend endpoint - not implemented in browser context
   */
  static async refreshToken(): Promise<OAuthResult> {
    return {
      success: false,
      error: "Token refresh requires backend implementation",
    };
  }
}
