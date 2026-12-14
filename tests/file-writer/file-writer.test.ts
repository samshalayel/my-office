// FileWriter Tests
// Ref: TL-4, HR-6, SC-5

import { describe, it, expect } from 'vitest';
import { write_file, getMaxFileSize, getAllowedRoot } from '../../src/tools/FileWriter';

describe('FileWriter - write_file', () => {
  describe('HR-6: Path validation and security', () => {
    it('should accept valid paths under /data root', () => {
      const result = write_file('/data/file.txt', 'content');
      expect(result.written).toBe(true);
      expect(result.path).toBe('/data/file.txt');
    });

    it('should accept paths without leading slash', () => {
      const result = write_file('data/file.txt', 'content');
      expect(result.written).toBe(true);
      expect(result.path).toBe('data/file.txt');
    });

    it('should reject paths with directory traversal (..) attempt', () => {
      const result = write_file('/data/../../../etc/passwd', 'content');
      expect(result.written).toBe(false);
      expect(result.bytes).toBe(0);
    });

    it('should reject paths with double slashes', () => {
      const result = write_file('/data//file.txt', 'content');
      expect(result.written).toBe(false);
      expect(result.bytes).toBe(0);
    });

    it('should reject paths outside allowed root', () => {
      const result = write_file('/etc/file.txt', 'content');
      expect(result.written).toBe(false);
      expect(result.bytes).toBe(0);
    });

    it('should reject paths with .. in various positions', () => {
      const paths = [
        '/data/../../file.txt',
        '/data/file/../../../etc/passwd',
        '/data/..\\..\\file.txt',
      ];

      paths.forEach(path => {
        const result = write_file(path, 'content');
        expect(result.written).toBe(false);
        expect(result.path).toBe(path);
      });
    });
  });

  describe('SC-5: Size constraints and trimming', () => {
    it('should accept content under 15KB limit', () => {
      const content = 'x'.repeat(5000); // 5000 bytes < 15KB
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBe(5000);
      expect(result.trimmed).toBeUndefined();
    });

    it('should trim content exceeding 15KB and mark as trimmed', () => {
      const content = 'x'.repeat(20000); // 20000 bytes > 15KB
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBeLessThanOrEqual(15 * 1024);
      expect(result.trimmed).toBe(true);
      expect(result.originalSize).toBe(20000);
    });

    it('should report exact size in bytes for small content', () => {
      const content = 'Hello, World!';
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBe(new TextEncoder().encode(content).length);
    });

    it('should handle exactly 15KB content without trimming', () => {
      const maxSize = getMaxFileSize();
      const content = 'x'.repeat(maxSize);
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBe(maxSize);
      expect(result.trimmed).toBeUndefined();
    });

    it('should trim by cutting low importance (trailing) content first', () => {
      const important = 'IMPORTANT_DATA';
      const lessImportant = '_trailing_low_priority_content'.repeat(2000);
      const content = important + lessImportant;

      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.trimmed).toBe(true);
      expect(result.bytes).toBeLessThanOrEqual(15 * 1024);

      // Trimmed content should start with important data
      // (This would be verified if we had access to the actual trimmed content)
    });

    it('should handle multi-byte UTF-8 characters correctly', () => {
      const content = 'مرحبا بالعالم'.repeat(2000); // Arabic text
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBeGreaterThan(0);
      expect(result.bytes).toBeLessThanOrEqual(15 * 1024);
    });

    it('should handle empty content', () => {
      const result = write_file('/data/file.txt', '');
      expect(result.written).toBe(true);
      expect(result.bytes).toBe(0);
    });

    it('should handle whitespace-only content', () => {
      const content = '   \n\n\t  ';
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBeGreaterThanOrEqual(0);
      expect(result.bytes).toBeLessThanOrEqual(15 * 1024);
    });
  });

  describe('Combined security and size constraints', () => {
    it('should reject invalid path regardless of content size', () => {
      const content = 'x'.repeat(1000);
      const result = write_file('../../../etc/file', content);
      expect(result.written).toBe(false);
      expect(result.bytes).toBe(0);
    });

    it('should return correct path in result even on failure', () => {
      const path = '/invalid/path/../../../test';
      const result = write_file(path, 'content');
      expect(result.path).toBe(path);
      expect(result.written).toBe(false);
    });

    it('should handle path with /data/ in middle but not at root', () => {
      const result = write_file('/usr/data/file.txt', 'content');
      expect(result.written).toBe(false); // Not under /data root
    });
  });

  describe('Return value structure', () => {
    it('should always return FileWriteResult with required fields', () => {
      const result = write_file('/data/file.txt', 'content');
      expect(result).toHaveProperty('written');
      expect(result).toHaveProperty('bytes');
      expect(result).toHaveProperty('path');
    });

    it('should include trimmed flag only when content was trimmed', () => {
      const smallContent = write_file('/data/small.txt', 'small');
      expect(smallContent.trimmed).toBeUndefined();

      const largeContent = write_file('/data/large.txt', 'x'.repeat(20000));
      expect(largeContent.trimmed).toBe(true);
      expect(largeContent.originalSize).toBeDefined();
    });
  });

  describe('Edge cases', () => {
    it('should handle paths with numbers and special characters', () => {
      const result = write_file('/data/file-2024_v1.backup.txt', 'content');
      expect(result.written).toBe(true);
    });

    it('should handle deeply nested valid paths', () => {
      const result = write_file('/data/dir1/dir2/dir3/file.txt', 'content');
      expect(result.written).toBe(true);
    });

    it('should handle very long content that needs significant trimming', () => {
      const content = 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. '.repeat(500);
      const result = write_file('/data/file.txt', content);
      expect(result.written).toBe(true);
      expect(result.bytes).toBeLessThanOrEqual(15 * 1024);
      expect(result.trimmed).toBe(true);
    });

    it('getMaxFileSize should return 15KB in bytes', () => {
      expect(getMaxFileSize()).toBe(15 * 1024);
    });

    it('getAllowedRoot should return /data', () => {
      expect(getAllowedRoot()).toBe('/data');
    });
  });
});
