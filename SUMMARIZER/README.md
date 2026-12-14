# Summarizer

A Python utility for summarizing message sequences using local Ollama LLM.

## Implementation

The Summarizer implements a sequential pipeline:
1. **build_prompt**: Format messages into a structured prompt
2. **truncate**: Ensure content fits within token limits  
3. **call_ollama**: Send to local Ollama instance and get summary
4. **validate**: Check summary quality and structure

## Requirements

- Python 3.8+
- Ollama running locally (default: http://localhost:11434)
- requests library

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from summarizer import Summarizer, SummarizerConfig, Message

# Create config
config = SummarizerConfig(
    ollama_url="http://localhost:11434",
    model="llama2"
)

# Create summarizer
summarizer = Summarizer(config)

# Create messages
messages = [
    Message(role="user", content="Explain quantum computing"),
    Message(role="assistant", content="Quantum computing uses qubits..."),
]

# Summarize
summary = summarizer.summarize(messages)
if summary:
    print(f"Summary: {summary.summary_text}")
    print(f"Topics: {summary.topics}")
```

## Configuration

Configuration can be provided via:
- Dictionary: `SummarizerConfig(**dict)`
- Environment variables: `OLLAMA_URL`, `OLLAMA_MODEL`, etc.
- JSON file: `ConfigLoader.from_json_file(path)`

## API

### MessageSummary

```python
@dataclass
class MessageSummary:
    original_length: int      # Characters in original
    summary_length: int       # Characters in summary
    summary_text: str         # The summary
    topics: List[str]         # Extracted topics
    sentiment: Optional[str]  # Sentiment if extracted
    timestamp: str            # When summary was created
```

### Summarizer.summarize()

```python
def summarize(messages: List[Message]) -> Optional[MessageSummary]
```

Summarizes a list of messages. Returns None if summarization fails validation.

### Summarizer.summarize_batch()

```python
def summarize_batch(message_batches: List[List[Message]]) -> List[Optional[MessageSummary]]
```

Summarizes multiple message batches in sequence.
