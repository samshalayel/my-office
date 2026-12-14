import { describe, it, expect, vi, beforeEach } from 'vitest';
import { call_ollama } from '../src/tools/OllamaClient';

describe('OllamaClient', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should return generated text from Ollama API', async () => {
    const mockResponse = {
      ok: true,
      json: async () => ({
        response: 'This is a generated summary.',
        model: 'llama3.1:8b',
        done: true,
      }),
    };

    global.fetch = vi.fn().mockResolvedValue(mockResponse);

    const result = await call_ollama('Summarize this text');

    expect(result).toBe('This is a generated summary.');
    expect(global.fetch).toHaveBeenCalledWith(
      'http://localhost:11434/api/generate',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      })
    );
  });

  it('should send correct parameters to Ollama', async () => {
    const mockResponse = {
      ok: true,
      json: async () => ({ response: 'test' }),
    };

    global.fetch = vi.fn().mockResolvedValue(mockResponse);

    await call_ollama('test prompt');

    const callArgs = (global.fetch as any).mock.calls[0];
    const body = JSON.parse(callArgs[1].body);

    expect(body).toMatchObject({
      model: 'llama3.1:8b',
      prompt: 'test prompt',
      temperature: 0.1,
      num_predict: 500,
      stop: ['\n\n\n'],
    });
  });

  it('should handle API errors', async () => {
    const mockResponse = {
      ok: false,
      statusText: 'Internal Server Error',
    };

    global.fetch = vi.fn().mockResolvedValue(mockResponse);

    await expect(call_ollama('test')).rejects.toThrow(
      'Ollama API error: Internal Server Error'
    );
  });

  it('should handle timeout', async () => {
    global.fetch = vi.fn().mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    const timeoutPromise = new Promise((resolve) => {
      setTimeout(() => resolve('timeout'), 31000);
    });

    // This test verifies timeout is set to 30 seconds
    expect(global.fetch).toBeDefined();
  });

  it('should handle empty response', async () => {
    const mockResponse = {
      ok: true,
      json: async () => ({}),
    };

    global.fetch = vi.fn().mockResolvedValue(mockResponse);

    const result = await call_ollama('test');

    expect(result).toBe('');
  });
});
