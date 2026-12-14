# T29: Output Validation Usage Guide

## Overview

The Output Validation module (`output-validator.ts`) provides comprehensive validation for summaries and text outputs throughout the POS application. It enforces three critical requirements:

1. **Line Limit**: Summaries must not exceed 3 lines
2. **Arabic Detection**: Summaries must contain Arabic characters
3. **Secret Pattern Detection**: Summaries must not contain sensitive patterns (sk_live_, ghp_, password=, api_key=, token=)

## API Reference

### `validateSummary(summary: string | undefined): ValidationResult`

Main validation function that checks all constraints.

**Parameters:**
- `summary`: The text to validate (string or undefined)

**Returns:**
```typescript
interface ValidationResult {
  ok: boolean;           // true if all validations pass
  summary: string;       // validated summary or fallback message
  errors?: string[];     // array of error messages (Arabic)
}
```

**Example:**
```typescript
const result = validateSummary('هذا ملخص صحيح');
if (result.ok) {
  console.log('Valid:', result.summary);
} else {
  console.log('Errors:', result.errors);
  console.log('Fallback:', result.summary); // "ملخص غير صحيح"
}
```

### `containsSecrets(text: string): boolean`

Checks if text contains any secret patterns.

**Detected Patterns:**
- `sk_live_` (Stripe key)
- `ghp_` (GitHub token)
- `password=` (Password literal)
- `api_key=` (API key literal)
- `token=` (Token literal)

**Example:**
```typescript
if (containsSecrets('password=secret123')) {
  // Don't store this text
}
```

### `hasArabicChars(text: string): boolean`

Checks if text contains Arabic characters.

**Example:**
```typescript
if (!hasArabicChars(inputText)) {
  showError('النص يجب أن يحتوي على أحرف عربية');
}
```

### `countLines(text: string): number`

Counts the number of lines (split by newline).

**Example:**
```typescript
if (countLines(summary) > 3) {
  // Exceeds line limit
}
```

### `sanitizeOutput(summary: string): string`

Sanitizes output by:
- Trimming whitespace
- Limiting to first 3 lines
- Trimming individual lines

**Example:**
```typescript
const clean = sanitizeOutput(userInput);
const result = validateSummary(clean);
```

### `getFallbackSummary(): string`

Returns the Arabic fallback message: "ملخص غير متاح"

**Example:**
```typescript
const displayText = result.ok ? result.summary : getFallbackSummary();
```

## Usage Patterns

### In Form Submissions

```typescript
const handleSummarySubmit = (summary: string) => {
  const validation = validateSummary(summary);
  
  if (!validation.ok) {
    // Show errors to user
    validation.errors?.forEach(error => {
      showError(error); // Error messages are in Arabic
    });
    return;
  }
  
  // Proceed with validated summary
  saveSummary(validation.summary);
};
```

### In Data Export

```typescript
const exportAccountSummary = (account: Account) => {
  const summary = generateAccountSummary(account);
  const validation = validateSummary(summary);
  
  return {
    ...account,
    summary: validation.summary, // Safe for export
  };
};
```

### In Display Layer

```typescript
const SummaryDisplay = ({ summary }: Props) => {
  const validation = validateSummary(summary);
  
  return (
    <div>
      {validation.ok ? (
        <p>{validation.summary}</p>
      ) : (
        <>
          <p>{getFallbackSummary()}</p>
          {process.env.NODE_ENV === 'development' && (
            <details>
              <summary>Validation Errors</summary>
              <ul>
                {validation.errors?.map((err, i) => <li key={i}>{err}</li>)}
              </ul>
            </details>
          )}
        </>
      )}
    </div>
  );
};
```

## Validation Rules

### Line Count (≤3)

✅ Valid:
```
السطر الأول
السطر الثاني
السطر الثالث
```

❌ Invalid:
```
السطر الأول
السطر الثاني
السطر الثالث
السطر الرابع (exceeds 3 lines)
```

### Arabic Characters (required)

✅ Valid:
```
فاتورة رقم 123
أحمد محمد - عميل
```

❌ Invalid:
```
Invoice #123 (English only)
```

### Secret Patterns (forbidden)

❌ Rejected:
```
sk_live_abc123        (Stripe key)
ghp_abcdefg           (GitHub token)
password=mysecret     (Password)
api_key=12345         (API key)
token=xyz789          (Token)
```

## Error Messages

All error messages are in Arabic:

| Validation | Error Message |
|---|---|
| Missing summary | `الملخص مطلوب` |
| Exceeds 3 lines | `الملخص يجب أن لا يتجاوز 3 أسطر (حالياً N أسطر)` |
| No Arabic | `الملخص يجب أن يحتوي على أحرف عربية` |
| Contains secrets | `تم اكتشاف أنماط حساسة محظورة: pattern1, pattern2` |

## Testing

The validator includes comprehensive test coverage (HR-6):

```bash
npm test -- output-validator.test.ts
```

**Test categories:**
- Valid summaries (single/multi-line)
- Boundary tests (exactly 3 lines vs 4 lines)
- Arabic detection (pure Arabic, mixed, with numbers)
- Secret pattern detection (all 5 patterns)
- Error reporting (single/multiple errors)
- Edge cases (empty, undefined, whitespace-only)
- Realistic transaction summaries

## Integration Points

The validator should be used in:

1. **LedgerStore.addEntry()** - Validate entry notes
2. **AccountManager** - Validate account names/descriptions
3. **UI Components** - Validate user input before submission
4. **Data Export** - Sanitize outputs in CSV/backup files
5. **Display Layers** - Fallback for invalid summaries

## Security Notes

⚠️ **Secret Detection:**
- This is a basic pattern detector for development/testing
- Not intended as a security boundary
- Uses literal string matching, not cryptographic analysis
- Should be paired with server-side validation in production systems

⚠️ **Arabic Validation:**
- Checks for Unicode Arabic character range (؀-ۿ)
- Accepts Arabic numbers (٠-٩)
- Mixed Arabic/English text accepted if Arabic present

## Migration Notes

For existing code using text summaries:

```typescript
// Before
const summary = account.notes;

// After
const { ok, summary: validated } = validateSummary(account.notes);
const displaySummary = validated;
```

## Future Enhancements

Possible improvements (not in MVP scope):
- Configurable line limits
- Support for other languages
- Expandable secret patterns
- Performance optimization for bulk validation
- Internationalized error messages
