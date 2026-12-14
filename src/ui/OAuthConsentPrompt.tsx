/**
 * [base-T16] OAuth Consent Prompt Component
 * Displays browser consent screen when no token exists (HITL-1)
 * Refs: HITL-1, TB-1
 */

import React, { useState } from "react";
import { OAuthService } from "../auth/OAuthService";

interface OAuthConsentPromptProps {
  onConsentApproved?: (token: string) => void;
  onConsentDenied?: () => void;
}

export const OAuthConsentPrompt: React.FC<OAuthConsentPromptProps> = ({
  onConsentApproved,
  onConsentDenied,
}) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleApprove = async () => {
    setIsLoading(true);
    setError(null);

    try {
      // HITL-1: Trigger browser consent flow
      const result = await OAuthService.initiateConsentFlow();

      if (result.success && result.token) {
        // Save token to storage
        const saveResult = OAuthService.saveToken(result.token);

        if (saveResult.success) {
          onConsentApproved?.(result.token.accessToken);
        } else {
          setError(saveResult.error || "Failed to save token");
        }
      } else {
        setError(
          result.error || "OAuth consent flow failed - awaiting approval"
        );
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred"
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeny = () => {
    OAuthService.clearToken();
    onConsentDenied?.();
  };

  return (
    <div
      style={{
        padding: "20px",
        border: "1px solid #ccc",
        borderRadius: "8px",
        maxWidth: "400px",
        margin: "20px auto",
      }}
    >
      <h2>OAuth Authorization Required</h2>
      <p>
        This is your first run. The application needs your authorization to
        access required services.
      </p>

      <div style={{ marginBottom: "15px" }}>
        <h3>Requested Permissions:</h3>
        <ul>
          <li>Read account information</li>
          <li>Write transaction data</li>
          <li>Access offline (if applicable)</li>
        </ul>
      </div>

      {error && (
        <div
          style={{
            padding: "10px",
            marginBottom: "15px",
            backgroundColor: "#fee",
            color: "#c33",
            borderRadius: "4px",
            fontSize: "0.9em",
          }}
        >
          <strong>Status:</strong> {error}
        </div>
      )}

      <div
        style={{
          display: "flex",
          gap: "10px",
          marginTop: "20px",
        }}
      >
        <button
          onClick={handleApprove}
          disabled={isLoading}
          style={{
            flex: 1,
            padding: "10px",
            backgroundColor: "#4CAF50",
            color: "white",
            border: "none",
            borderRadius: "4px",
            cursor: isLoading ? "not-allowed" : "pointer",
            opacity: isLoading ? 0.6 : 1,
          }}
        >
          {isLoading ? "Processing..." : "I Approve"}
        </button>
        <button
          onClick={handleDeny}
          disabled={isLoading}
          style={{
            flex: 1,
            padding: "10px",
            backgroundColor: "#f44336",
            color: "white",
            border: "none",
            borderRadius: "4px",
            cursor: isLoading ? "not-allowed" : "pointer",
            opacity: isLoading ? 0.6 : 1,
          }}
        >
          Deny
        </button>
      </div>

      <div style={{ marginTop: "15px", fontSize: "0.85em", color: "#666" }}>
        <strong>Note:</strong> Your authorization is stored locally in browser
        storage. HITL-1 approval from administrator may be required.
      </div>
    </div>
  );
};
