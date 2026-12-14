# TL-3: Ollama Client

## Overview
Implements a client for the Ollama local LLM API for text generation and summarization.

## Setup Requirements
1. Ollama must be running locally at `http://localhost:11434`
2. Model `llama3.1:8b` must be installed: `ollama pull llama3.1:8b`

## API Reference

### `call_ollama(prompt: string): Promise<string>`

Sends a prompt to the Ollama API and returns the generated text.

**Parameters:**
- `prompt` (string): The input text to send to the model

**Returns:**
- `Promise<string>`: The generated text from the model

**Configuration:**
- Endpoint: `http://localhost:11434/api/generate`
- Model: `llama3.1:8b`
- Temperature: 0.1 (low randomness, deterministic output)
- Max tokens: 500
- Stop sequences: `['\n\n\n']` (stops on three newlines)
- Timeout: 30 seconds

**Example:**
```typescript
import { call_ollama } from './tools/OllamaClient';

try {
  const summary = await call_ollama('Summarize the following text: ...');
  console.log(summary);
} catch (error) {
  console.error('Failed to generate summary:', error);
}
```

## Error Handling

The function throws an error in the following cases:
- API returns non-2xx status code
- Request times out (30 seconds)
- Network connection fails
- JSON parsing fails

## Testing

Run tests with: `npm test`

Tests verify:
- Correct API endpoint and parameters
- Proper timeout handling
- Error handling
- Empty response handling
- Response parsing

## Integration Notes

- Slice: 5 (Summarizer)
- Trace IDs: TL-3, MIT-4, TB-2, C-5
- Tags: tool, ollama, timeout
- Uses native Fetch API (no external dependencies)
