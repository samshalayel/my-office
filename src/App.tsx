import React, { useState, useEffect } from 'react';
import { checkOAuthStatus, type InitializationState } from './auth/OAuthInitializer';
import { OAuthConsentPrompt } from './ui/OAuthConsentPrompt';

export default function App() {
  const [oauthStatus, setOAuthStatus] = useState<InitializationState | null>(null);
  const [isInitializing, setIsInitializing] = useState(true);

  useEffect(() => {
    // [base-T16] Check OAuth status on app startup
    checkOAuthStatus()
      .then(status => {
        setOAuthStatus(status);
        setIsInitializing(false);
      })
      .catch(err => {
        console.error('OAuth initialization failed:', err);
        setOAuthStatus({
          hasToken: false,
          needsConsent: false,
          error: 'Failed to check OAuth status'
        });
        setIsInitializing(false);
      });
  }, []);

  const handleConsentApproved = () => {
    // HITL-1: User approved consent
    // Token is now saved to localStorage
    setOAuthStatus(prev => prev ? { ...prev, hasToken: true, needsConsent: false } : null);
  };

  const handleConsentDenied = () => {
    // User denied consent - show message
    setOAuthStatus(prev => prev ? { ...prev, hasToken: false, needsConsent: false } : null);
  };

  if (isInitializing) {
    return (
      <div>
        <h1>المكتب - POS Ledger</h1>
        <p>Initializing...</p>
      </div>
    );
  }

  if (oauthStatus?.needsConsent) {
    return (
      <div>
        <h1>المكتب - POS Ledger</h1>
        <OAuthConsentPrompt
          onConsentApproved={handleConsentApproved}
          onConsentDenied={handleConsentDenied}
        />
      </div>
    );
  }

  return (
    <div>
      <h1>المكتب - POS Ledger</h1>
      <p>Project structure initialized</p>
      {oauthStatus?.hasToken && <p style={{ color: 'green' }}>✓ OAuth authenticated</p>}
      {oauthStatus?.error && <p style={{ color: 'red' }}>Note: {oauthStatus.error}</p>}
    </div>
  );
}
