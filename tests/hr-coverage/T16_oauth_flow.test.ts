/**
 * [base-T16] OAuth Flow Tests
 * HR-11: First run oauth token detection and consent flow
 * HR-12: Token persistence in localStorage (browser only)
 * HR-13: HITL-1 approval requirement for consent
 * Refs: HITL-1, K-1, TB-1
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { OAuthService, type OAuthToken } from "../../src/auth/OAuthService";
import { checkOAuthStatus } from "../../src/auth/OAuthInitializer";

describe("T16: OAuth Flow", () => {
  beforeEach(() => {
    // Clear localStorage before each test
    localStorage.clear();
  });

  describe("HR-11: First run token detection", () => {
    it("should return false when no token exists", () => {
      const hasToken = OAuthService.hasValidToken();
      expect(hasToken).toBe(false);
    });

    it("should trigger consent flow when no token on first run", async () => {
      const status = await checkOAuthStatus();

      expect(status.hasToken).toBe(false);
      expect(status.needsConsent).toBe(true);
      expect(status.error).toContain("HITL-1");
    });
  });

  describe("HR-12: Token persistence", () => {
    it("should save token to localStorage", () => {
      const token: OAuthToken = {
        accessToken: "test_token_xyz",
        refreshToken: "refresh_token_abc",
        expiresAt: Date.now() + 3600000, // 1 hour from now
        scope: ["read", "write"],
      };

      const result = OAuthService.saveToken(token);

      expect(result.success).toBe(true);
      expect(localStorage.getItem("oauth_token")).toBeTruthy();
    });

    it("should retrieve saved token from localStorage", () => {
      const originalToken: OAuthToken = {
        accessToken: "test_token_xyz",
        refreshToken: "refresh_token_abc",
        expiresAt: Date.now() + 3600000,
        scope: ["read", "write"],
      };

      OAuthService.saveToken(originalToken);
      const retrieved = OAuthService.getStoredToken();

      expect(retrieved).not.toBeNull();
      expect(retrieved?.accessToken).toBe(originalToken.accessToken);
      expect(retrieved?.scope).toEqual(originalToken.scope);
    });

    it("should return true for hasValidToken after saving", () => {
      const token: OAuthToken = {
        accessToken: "test_token",
        expiresAt: Date.now() + 3600000, // Valid for 1 hour
        scope: ["read"],
      };

      OAuthService.saveToken(token);
      expect(OAuthService.hasValidToken()).toBe(true);
    });
  });

  describe("HR-13: HITL-1 approval requirement", () => {
    it("should indicate HITL-1 approval needed in consent flow", async () => {
      const result = await OAuthService.initiateConsentFlow();

      expect(result.success).toBe(false);
      expect(result.error).toContain("HITL-1");
      expect(result.error).toContain("human approval");
    });

    it("should mark consent flow as blocked without approval", async () => {
      const status = await checkOAuthStatus();

      expect(status.error).toContain("HITL-1");
      expect(status.needsConsent).toBe(true);
    });
  });

  describe("Token expiry handling", () => {
    it("should return false for expired token", () => {
      const expiredToken: OAuthToken = {
        accessToken: "expired_token",
        expiresAt: Date.now() - 1000, // Expired 1 second ago
        scope: ["read"],
      };

      OAuthService.saveToken(expiredToken);
      expect(OAuthService.hasValidToken()).toBe(false);
    });

    it("should return false if token is expiring soon (< 5 min buffer)", () => {
      const almostExpiredToken: OAuthToken = {
        accessToken: "almost_expired_token",
        expiresAt: Date.now() + 60000, // Expires in 1 minute (less than 5 min buffer)
        scope: ["read"],
      };

      OAuthService.saveToken(almostExpiredToken);
      expect(OAuthService.hasValidToken()).toBe(false);
    });

    it("should return true if token is valid beyond buffer", () => {
      const validToken: OAuthToken = {
        accessToken: "valid_token",
        expiresAt: Date.now() + 600000, // Expires in 10 minutes (more than 5 min buffer)
        scope: ["read"],
      };

      OAuthService.saveToken(validToken);
      expect(OAuthService.hasValidToken()).toBe(true);
    });
  });

  describe("Token management", () => {
    it("should clear token from storage", () => {
      const token: OAuthToken = {
        accessToken: "test_token",
        expiresAt: Date.now() + 3600000,
        scope: ["read"],
      };

      OAuthService.saveToken(token);
      expect(OAuthService.hasValidToken()).toBe(true);

      OAuthService.clearToken();
      expect(OAuthService.hasValidToken()).toBe(false);
    });

    it("should handle malformed token data gracefully", () => {
      localStorage.setItem("oauth_token", "invalid json {{{");

      const token = OAuthService.getStoredToken();
      expect(token).toBeNull();
    });

    it("should return false for hasValidToken on parse error", () => {
      localStorage.setItem("oauth_token", "not valid json");

      expect(OAuthService.hasValidToken()).toBe(false);
    });
  });

  describe("Browser limitations", () => {
    it("should indicate that file system operations are not available in browser", () => {
      // Browser environment cannot:
      // - Write files with 600 permissions
      // - Access OS keyring
      // - Direct filesystem access

      const token: OAuthToken = {
        accessToken: "token",
        expiresAt: Date.now() + 3600000,
        scope: ["read"],
      };

      const result = OAuthService.saveToken(token);

      // Token saved to localStorage, not filesystem
      expect(result.success).toBe(true);
      expect(localStorage.getItem("oauth_token")).toBeTruthy();

      // Note: 600 permissions and OS keyring not applicable in browser context
    });
  });
});
