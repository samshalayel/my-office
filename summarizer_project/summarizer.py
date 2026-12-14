"""
Summarizer module for condensing message sequences using local LLM.
Implements: sequential loop, build_prompt -> truncate -> call_ollama -> validate
Task T26: MIT-1 - Uses fixed prompt template from prompts.py
Task T27: MIT-2/HR-4 - Token truncation using tiktoken cl100k_base encoding
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
import json
import requests
from datetime import datetime
import tiktoken
from prompts import get_summary_prompt


@dataclass
class Message:
    """Single message in a conversation."""
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: Optional[str] = None


@dataclass
class MessageSummary:
    """Summary of a message or sequence of messages."""
    original_length: int
    summary_length: int
    summary_text: str
    topics: List[str]
    sentiment: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


def truncate_tokens(text: str, max_tokens: int = 2000, model: str = 'llama3.1:8b') -> str:
    """
    Truncate text to a maximum number of tokens using tiktoken.

    Task T27: MIT-2/HR-4 - Uses tiktoken cl100k_base encoding for accurate token counting.

    Args:
        text: The text to truncate
        max_tokens: Maximum number of tokens to keep (default: 2000)
        model: Model identifier for token counting (default: 'llama3.1:8b')

    Returns:
        Truncated text that fits within the token limit
    """
    try:
        # Use cl100k_base encoding (compatible with modern LLMs)
        encoding = tiktoken.get_encoding("cl100k_base")

        # Tokenize the input text
        tokens = encoding.encode(text)

        # If already within limit, return as is
        if len(tokens) <= max_tokens:
            return text

        # Truncate to max_tokens and decode back to text
        truncated_tokens = tokens[:max_tokens]
        truncated_text = encoding.decode(truncated_tokens)

        return truncated_text

    except Exception as e:
        # Fallback to character-based truncation if tiktoken fails
        char_limit = max_tokens * 4
        if len(text) <= char_limit:
            return text
        return text[:char_limit].rsplit(' ', 1)[0] + "..."


class SummarizerConfig:
    """Configuration for the Summarizer."""

    def __init__(self,
                 ollama_url: str = "http://localhost:11434",
                 model: str = "llama2",
                 max_tokens: int = 150,
                 temperature: float = 0.3,
                 timeout: int = 30):
        self.ollama_url = ollama_url
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.timeout = timeout


class Summarizer:
    """
    Summarizes sequences of messages using a local Ollama LLM.
    
    Process:
    1. build_prompt: Format messages into a prompt
    2. truncate: Ensure content fits within token limits
    3. call_ollama: Send to local LLM and get summary
    4. validate: Check summary quality and structure
    """
    
    def __init__(self, config: SummarizerConfig):
        """Initialize with configuration."""
        self.config = config
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration parameters."""
        if not self.config.ollama_url:
            raise ValueError("ollama_url is required")
        if not self.config.model:
            raise ValueError("model is required")
        if self.config.max_tokens < 50:
            raise ValueError("max_tokens must be at least 50")
        if not (0.0 <= self.config.temperature <= 2.0):
            raise ValueError("temperature must be between 0.0 and 2.0")
    
    def _build_prompt(self, messages: List[Message]) -> str:
        """Build a fixed structured prompt from messages using predefined template.

        Task T26: MIT-1 - Uses fixed prompt constant with clear separator
        and Arabic instructions. No dynamic prompt construction.
        """
        # Format messages content
        content_lines = []
        for msg in messages:
            role_label = msg.role.upper()
            content_lines.append(f"{role_label}: {msg.content}")

        content = "\n".join(content_lines)

        # Use fixed prompt template from prompts module
        return get_summary_prompt(content, prompt_type="message")
    
    def _truncate(self, text: str, approx_tokens: int = 500) -> str:
        """Truncate text to approximate token limit using tiktoken encoding.

        Task T27: MIT-2/HR-4 - Uses tiktoken cl100k_base for accurate token counting.
        """
        return truncate_tokens(text, max_tokens=approx_tokens, model=self.config.model)
    
    def _call_ollama(self, prompt: str) -> Optional[str]:
        """Call Ollama API to generate summary."""
        try:
            payload = {
                "model": self.config.model,
                "prompt": prompt,
                "stream": False,
                "temperature": self.config.temperature,
            }
            
            response = requests.post(
                f"{self.config.ollama_url}/api/generate",
                json=payload,
                timeout=self.config.timeout
            )
            
            response.raise_for_status()
            result = response.json()
            return result.get("response", "").strip()
        
        except requests.exceptions.ConnectionError:
            raise RuntimeError(f"Cannot connect to Ollama at {self.config.ollama_url}")
        except requests.exceptions.Timeout:
            raise RuntimeError(f"Ollama request timed out (timeout={self.config.timeout}s)")
        except Exception as e:
            raise RuntimeError(f"Ollama API error: {str(e)}")
    
    def _validate_summary(self, summary: str) -> bool:
        """Validate that summary meets quality criteria."""
        if not summary:
            return False
        if len(summary.strip()) < 10:  # Too short
            return False
        if len(summary.split()) > self.config.max_tokens:  # Approximate token check
            return False
        return True
    
    def _extract_topics(self, summary: str) -> List[str]:
        """Extract potential topics from summary (simple heuristic)."""
        # Very basic extraction - in production would use NLP
        topics = []
        lines = summary.split('\n')
        for line in lines:
            if any(marker in line for marker in ['-', '•', '*']):
                topic = line.strip('- •*').strip()
                if topic and len(topic) < 50:
                    topics.append(topic)
        return topics[:5]  # Limit to 5 topics
    
    def summarize(self, messages: List[Message]) -> Optional[MessageSummary]:
        """
        Summarize a list of messages.
        
        Args:
            messages: List of Message objects to summarize
            
        Returns:
            MessageSummary object with summary text and metadata, or None if failed
            
        Raises:
            ValueError: If messages list is empty or invalid
            RuntimeError: If Ollama connection/API fails
        """
        if not messages:
            raise ValueError("Cannot summarize empty message list")
        
        if not all(isinstance(m, Message) for m in messages):
            raise ValueError("All items must be Message objects")
        
        # Step 1: Build prompt
        prompt = self._build_prompt(messages)
        
        # Step 2: Truncate
        truncated_prompt = self._truncate(prompt)
        
        # Step 3: Call Ollama
        summary_text = self._call_ollama(truncated_prompt)
        
        if not summary_text:
            return None
        
        # Step 4: Validate
        if not self._validate_summary(summary_text):
            return None
        
        # Build result
        topics = self._extract_topics(summary_text)
        
        return MessageSummary(
            original_length=sum(len(m.content) for m in messages),
            summary_length=len(summary_text),
            summary_text=summary_text,
            topics=topics,
            sentiment=None  # Could be extracted with additional processing
        )
    
    def summarize_batch(self, 
                       message_batches: List[List[Message]]) -> List[Optional[MessageSummary]]:
        """
        Summarize multiple batches of messages.
        
        Args:
            message_batches: List of message lists to summarize
            
        Returns:
            List of MessageSummary objects (None for failed summaries)
        """
        results = []
        for batch in message_batches:
            try:
                summary = self.summarize(batch)
                results.append(summary)
            except Exception as e:
                # Log error but continue with next batch
                print(f"Warning: Failed to summarize batch: {str(e)}")
                results.append(None)
        return results
