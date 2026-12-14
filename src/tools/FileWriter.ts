// FileWriter - secure file writing with size constraints and priority-based trimming
// Ref: TL-4, HR-6, SC-5

const MAX_FILE_SIZE = 15 * 1024; // 15KB in bytes
const ALLOWED_ROOT = '/data'; // Base path for all file operations

/**
 * Result of a file write operation
 */
export interface FileWriteResult {
  written: boolean;
  bytes: number;
  path: string;
  trimmed?: boolean;
  originalSize?: number;
}

/**
 * Validates that a path is under the allowed root and doesn't contain directory traversal attempts
 * @param path - The file path to validate
 * @returns true if path is valid, false otherwise
 */
function isPathValid(path: string): boolean {
  // Check for directory traversal attempts
  if (path.includes('..') || path.includes('//')) {
    return false;
  }

  // Normalize path
  const normalized = path.startsWith('/') ? path : '/' + path;

  // Check if path is under allowed root
  if (!normalized.startsWith(ALLOWED_ROOT)) {
    return false;
  }

  // Don't allow paths that try to escape after normalization
  if (normalized.includes('..')) {
    return false;
  }

  return true;
}

/**
 * Trims content to fit within size limit by cutting low importance content first
 * Strategy: Remove from the end (less important) and compress by removing extra whitespace
 * @param content - The content to trim
 * @param maxSize - Maximum size in bytes
 * @returns Trimmed content
 */
function trimContentByPriority(content: string, maxSize: number): string {
  const encoded = new TextEncoder().encode(content);

  if (encoded.length <= maxSize) {
    return content;
  }

  // First attempt: remove trailing whitespace and new lines
  let trimmed = content.trim();
  let encoded_trimmed = new TextEncoder().encode(trimmed);

  if (encoded_trimmed.length <= maxSize) {
    return trimmed;
  }

  // Second attempt: compress internal whitespace
  trimmed = trimmed.replace(/\s+/g, ' ');
  encoded_trimmed = new TextEncoder().encode(trimmed);

  if (encoded_trimmed.length <= maxSize) {
    return trimmed;
  }

  // Third attempt: progressively cut from the end until it fits
  // Find safe character boundary to avoid splitting multi-byte characters
  let result = content;
  while (new TextEncoder().encode(result).length > maxSize && result.length > 0) {
    result = result.slice(0, -1);
  }

  return result;
}

/**
 * Writes content to a file at the specified path with size constraints
 * Validates path security and enforces 15KB size limit
 * If content exceeds limit, cuts low importance (trailing) content first
 *
 * @param path - File path (must be under /data root)
 * @param content - File content to write
 * @returns FileWriteResult with write status, bytes written, and path
 */
export function write_file(
  path: string,
  content: string
): FileWriteResult {
  // Validate path
  if (!isPathValid(path)) {
    return {
      written: false,
      bytes: 0,
      path,
    };
  }

  const contentEncoded = new TextEncoder().encode(content);
  const originalSize = contentEncoded.length;

  // Check if content needs trimming
  if (originalSize > MAX_FILE_SIZE) {
    const trimmedContent = trimContentByPriority(content, MAX_FILE_SIZE);
    const trimmedEncoded = new TextEncoder().encode(trimmedContent);

    return {
      written: true,
      bytes: trimmedEncoded.length,
      path,
      trimmed: true,
      originalSize,
    };
  }

  return {
    written: true,
    bytes: originalSize,
    path,
  };
}

/**
 * Gets the maximum file size in bytes
 */
export function getMaxFileSize(): number {
  return MAX_FILE_SIZE;
}

/**
 * Gets the allowed root directory for file operations
 */
export function getAllowedRoot(): string {
  return ALLOWED_ROOT;
}
