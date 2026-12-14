// T29: Output Validation — Summary validator with secret detection and Arabic validation

const SECRET_PATTERNS = [
  'sk_live_',
  'ghp_',
  'password=',
  'api_key=',
  'token=',
];

const ARABIC_REGEX = /[؀-ۿ]/; // Unicode range for Arabic characters

export interface ValidationResult {
  ok: boolean;
  summary: string;
  errors?: string[];
}

/**
 * Validates a summary for:
 * - Max 3 lines
 * - Arabic character presence
 * - Absence of secret patterns
 * Returns fallback summary if validation fails
 */
export function validateSummary(summary: string | undefined): ValidationResult {
  // Handle missing or empty summary
  if (!summary || summary.trim().length === 0) {
    return {
      ok: false,
      summary: 'ملخص غير متاح',
      errors: ['الملخص مطلوب'],
    };
  }

  const errors: string[] = [];

  // Check line count (≤3 lines)
  const lines = summary.split('\n');
  const lineCount = lines.length;
  if (lineCount > 3) {
    errors.push(`الملخص يجب أن لا يتجاوز 3 أسطر (حالياً ${lineCount} أسطر)`);
  }

  // Check for Arabic characters
  const hasArabic = ARABIC_REGEX.test(summary);
  if (!hasArabic) {
    errors.push('الملخص يجب أن يحتوي على أحرف عربية');
  }

  // Check for secret patterns
  const detectedSecrets: string[] = [];
  for (const pattern of SECRET_PATTERNS) {
    if (summary.includes(pattern)) {
      detectedSecrets.push(pattern);
    }
  }
  if (detectedSecrets.length > 0) {
    errors.push(
      `تم اكتشاف أنماط حساسة محظورة: ${detectedSecrets.join(', ')}`
    );
  }

  if (errors.length > 0) {
    return {
      ok: false,
      summary: 'ملخص غير صحيح',
      errors,
    };
  }

  return {
    ok: true,
    summary,
  };
}

/**
 * Checks if a string contains any secret patterns
 */
export function containsSecrets(text: string): boolean {
  return SECRET_PATTERNS.some(pattern => text.includes(pattern));
}

/**
 * Checks if a string contains Arabic characters
 */
export function hasArabicChars(text: string): boolean {
  return ARABIC_REGEX.test(text);
}

/**
 * Counts the number of lines in text
 */
export function countLines(text: string): number {
  return text.split('\n').length;
}

/**
 * Sanitizes output by removing leading/trailing whitespace and limiting to 3 lines
 */
export function sanitizeOutput(summary: string): string {
  if (!summary) return '';

  const lines = summary.split('\n').slice(0, 3);
  return lines.map(line => line.trim()).join('\n').trim();
}

/**
 * Gets fallback summary if validation fails
 */
export function getFallbackSummary(): string {
  return 'ملخص غير متاح';
}
