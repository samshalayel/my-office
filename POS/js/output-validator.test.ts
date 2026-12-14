// Tests for T29: Output Validation — HR-6 coverage

import {
  validateSummary,
  containsSecrets,
  hasArabicChars,
  countLines,
  sanitizeOutput,
  getFallbackSummary,
} from './output-validator';

describe('HR-6: Output Validation', () => {
  describe('validateSummary', () => {
    // Test: Valid Arabic summary within 3 lines, no secrets
    it('should accept valid Arabic summary', () => {
      const result = validateSummary('هذا ملخص صحيح');
      expect(result.ok).toBe(true);
      expect(result.summary).toBe('هذا ملخص صحيح');
      expect(result.errors).toBeUndefined();
    });

    // Test: Multi-line valid summary
    it('should accept valid multi-line Arabic summary (3 lines max)', () => {
      const result = validateSummary('السطر الأول\nالسطر الثاني\nالسطر الثالث');
      expect(result.ok).toBe(true);
      expect(result.errors).toBeUndefined();
    });

    // Test: Exceeds 3 lines
    it('should reject summary exceeding 3 lines', () => {
      const result = validateSummary(
        'السطر الأول\nالسطر الثاني\nالسطر الثالث\nالسطر الرابع'
      );
      expect(result.ok).toBe(false);
      expect(result.summary).toBe('ملخص غير صحيح');
      expect(result.errors).toContainEqual(
        expect.stringContaining('3 أسطر')
      );
    });

    // Test: Missing Arabic characters
    it('should reject summary without Arabic characters', () => {
      const result = validateSummary('English text only');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('أحرف عربية')
      );
    });

    // Test: Contains sk_live_ secret
    it('should reject summary containing sk_live_ pattern', () => {
      const result = validateSummary('هذا نص يحتوي على sk_live_ سر');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('sk_live_')
      );
    });

    // Test: Contains ghp_ secret
    it('should reject summary containing ghp_ pattern', () => {
      const result = validateSummary('نص يحتوي ghp_ على سر');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('ghp_')
      );
    });

    // Test: Contains password= secret
    it('should reject summary containing password= pattern', () => {
      const result = validateSummary('نص يحتوي على password=secret123');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('password=')
      );
    });

    // Test: Contains api_key= secret
    it('should reject summary containing api_key= pattern', () => {
      const result = validateSummary('نص يحتوي على api_key=12345');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('api_key=')
      );
    });

    // Test: Contains token= secret
    it('should reject summary containing token= pattern', () => {
      const result = validateSummary('نص يحتوي على token=xyz789');
      expect(result.ok).toBe(false);
      expect(result.errors).toContainEqual(
        expect.stringContaining('token=')
      );
    });

    // Test: Empty summary
    it('should reject empty summary', () => {
      const result = validateSummary('');
      expect(result.ok).toBe(false);
      expect(result.summary).toBe('ملخص غير صحيح');
    });

    // Test: Undefined summary
    it('should reject undefined summary', () => {
      const result = validateSummary(undefined);
      expect(result.ok).toBe(false);
      expect(result.summary).toBe('ملخص غير صحيح');
    });

    // Test: Whitespace-only summary
    it('should reject whitespace-only summary', () => {
      const result = validateSummary('   \n  \t  ');
      expect(result.ok).toBe(false);
      expect(result.summary).toBe('ملخص غير صحيح');
    });

    // Test: Multiple validation errors
    it('should report multiple validation errors', () => {
      const result = validateSummary(
        'English only\nwithout Arabic\nand contains ghp_\nand too many lines'
      );
      expect(result.ok).toBe(false);
      expect(result.errors?.length).toBeGreaterThanOrEqual(2);
    });

    // Test: Arabic with numbers and symbols
    it('should accept Arabic with numbers and symbols', () => {
      const result = validateSummary('فاتورة رقم 123 بقيمة 500 ريال');
      expect(result.ok).toBe(true);
      expect(result.errors).toBeUndefined();
    });

    // Test: Arabic mixed with English
    it('should accept Arabic mixed with English/numbers', () => {
      const result = validateSummary('ملخص عن عملية Sale #12345');
      expect(result.ok).toBe(true);
    });

    // Fallback summary on validation failure
    it('should return fallback summary on validation failure', () => {
      const result = validateSummary('English only text');
      expect(result.ok).toBe(false);
      expect(result.summary).toBe('ملخص غير صحيح');
    });
  });

  describe('containsSecrets', () => {
    it('should detect sk_live_ pattern', () => {
      expect(containsSecrets('prefix sk_live_ suffix')).toBe(true);
      expect(containsSecrets('no secrets here')).toBe(false);
    });

    it('should detect ghp_ pattern', () => {
      expect(containsSecrets('token ghp_abcd')).toBe(true);
      expect(containsSecrets('public token')).toBe(false);
    });

    it('should detect password= pattern', () => {
      expect(containsSecrets('password=mysecret')).toBe(true);
      expect(containsSecrets('pass my secret')).toBe(false);
    });

    it('should detect api_key= pattern', () => {
      expect(containsSecrets('api_key=12345')).toBe(true);
      expect(containsSecrets('my api key')).toBe(false);
    });

    it('should detect token= pattern', () => {
      expect(containsSecrets('token=xyz')).toBe(true);
      expect(containsSecrets('token value')).toBe(false);
    });

    it('should detect multiple secret patterns', () => {
      expect(
        containsSecrets('contains sk_live_ and ghp_ and password=abc')
      ).toBe(true);
    });
  });

  describe('hasArabicChars', () => {
    it('should detect Arabic characters', () => {
      expect(hasArabicChars('مرحبا')).toBe(true);
      expect(hasArabicChars('السلام عليكم')).toBe(true);
    });

    it('should not detect Arabic in English text', () => {
      expect(hasArabicChars('hello world')).toBe(false);
      expect(hasArabicChars('123456')).toBe(false);
    });

    it('should detect Arabic mixed with English', () => {
      expect(hasArabicChars('hello مرحبا world')).toBe(true);
    });

    it('should detect Arabic digits (٠-٩)', () => {
      expect(hasArabicChars('١٢٣')).toBe(true);
    });

    it('should handle empty string', () => {
      expect(hasArabicChars('')).toBe(false);
    });
  });

  describe('countLines', () => {
    it('should count single line', () => {
      expect(countLines('single line')).toBe(1);
    });

    it('should count multiple lines', () => {
      expect(countLines('line 1\nline 2\nline 3')).toBe(3);
    });

    it('should count lines correctly with trailing newline', () => {
      expect(countLines('line 1\nline 2\n')).toBe(3);
    });

    it('should handle empty string', () => {
      expect(countLines('')).toBe(1);
    });
  });

  describe('sanitizeOutput', () => {
    it('should trim whitespace', () => {
      expect(sanitizeOutput('  text  ')).toBe('text');
    });

    it('should limit to 3 lines', () => {
      const result = sanitizeOutput('line 1\nline 2\nline 3\nline 4\nline 5');
      expect(countLines(result)).toBe(3);
    });

    it('should trim individual lines', () => {
      expect(sanitizeOutput('  line 1  \n  line 2  \n  line 3  ')).toBe(
        'line 1\nline 2\nline 3'
      );
    });

    it('should handle empty string', () => {
      expect(sanitizeOutput('')).toBe('');
    });

    it('should handle whitespace-only', () => {
      expect(sanitizeOutput('   \n   \n   ')).toBe('');
    });
  });

  describe('getFallbackSummary', () => {
    it('should return Arabic fallback message', () => {
      const fallback = getFallbackSummary();
      expect(fallback).toBe('ملخص غير متاح');
      expect(hasArabicChars(fallback)).toBe(true);
    });
  });

  // Edge cases and integration
  describe('Edge cases', () => {
    it('should handle exactly 3 lines boundary', () => {
      const summary = 'line 1\nline 2\nline 3';
      const result = validateSummary(summary);
      expect(result.ok).toBe(true);
    });

    it('should reject at 4 lines boundary', () => {
      const summary = 'line 1\nline 2\nline 3\nline 4';
      const result = validateSummary(summary);
      expect(result.ok).toBe(false);
    });

    it('should handle mixed Arabic and English with secrets', () => {
      const result = validateSummary('ملخص English مع sk_live_');
      expect(result.ok).toBe(false);
      // Should report both: Arabic detected but secrets found
    });

    it('should validate realistic transaction summary', () => {
      const summary = 'عملية بيع بقيمة 500\nدفع من عميل\n11 نوفمبر 2026';
      const result = validateSummary(summary);
      expect(result.ok).toBe(true);
    });

    it('should validate realistic account summary', () => {
      const summary = 'حساب: محمد أحمد\nجانب: عملاء\nرصيد: 1500 ريال';
      const result = validateSummary(summary);
      expect(result.ok).toBe(true);
    });
  });
});
