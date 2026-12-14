"""
Configuration management for Summarizer.
"""

from typing import Dict, Any
import json
import os


class ConfigLoader:
    """Load and manage Summarizer configuration."""
    
    @staticmethod
    def from_dict(config_dict: Dict[str, Any]) -> 'SummarizerConfig':
        """Create config from dictionary."""
        from summarizer import SummarizerConfig
        return SummarizerConfig(**config_dict)
    
    @staticmethod
    def from_env() -> 'SummarizerConfig':
        """Load config from environment variables."""
        from summarizer import SummarizerConfig
        return SummarizerConfig(
            ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "llama2"),
            max_tokens=int(os.getenv("SUMMARIZER_MAX_TOKENS", "150")),
            temperature=float(os.getenv("SUMMARIZER_TEMPERATURE", "0.3")),
            timeout=int(os.getenv("SUMMARIZER_TIMEOUT", "30"))
        )
    
    @staticmethod
    def from_json_file(filepath: str) -> 'SummarizerConfig':
        """Load config from JSON file."""
        from summarizer import SummarizerConfig
        with open(filepath, 'r') as f:
            config_dict = json.load(f)
        return SummarizerConfig(**config_dict)


# Default configuration
DEFAULT_CONFIG = {
    "ollama_url": "http://localhost:11434",
    "model": "llama2",
    "max_tokens": 150,
    "temperature": 0.3,
    "timeout": 30
}
