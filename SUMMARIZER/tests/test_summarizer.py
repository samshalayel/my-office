"""
Unit tests for Summarizer.
"""

import pytest
from summarizer import Summarizer, SummarizerConfig, Message, MessageSummary


class TestSummarizerConfig:
    """Test configuration validation."""
    
    def test_valid_config(self):
        """Test creating valid configuration."""
        config = SummarizerConfig(
            ollama_url="http://localhost:11434",
            model="llama2"
        )
        assert config.ollama_url == "http://localhost:11434"
        assert config.model == "llama2"
    
    def test_invalid_max_tokens(self):
        """Test that invalid max_tokens raises error."""
        with pytest.raises(ValueError):
            SummarizerConfig(max_tokens=20)
    
    def test_invalid_temperature(self):
        """Test that invalid temperature raises error."""
        with pytest.raises(ValueError):
            SummarizerConfig(temperature=-0.1)


class TestSummarizer:
    """Test Summarizer class."""
    
    @pytest.fixture
    def config(self):
        return SummarizerConfig()
    
    @pytest.fixture
    def summarizer(self, config):
        return Summarizer(config)
    
    def test_build_prompt(self, summarizer):
        """Test prompt building."""
        messages = [
            Message(role="user", content="Hello"),
            Message(role="assistant", content="Hi there!")
        ]
        prompt = summarizer._build_prompt(messages)
        assert "USER: Hello" in prompt
        assert "ASSISTANT: Hi there!" in prompt
        assert "Summarize" in prompt
    
    def test_truncate(self, summarizer):
        """Test text truncation."""
        long_text = "a " * 300  # 600 chars
        truncated = summarizer._truncate(long_text, 50)
        assert len(truncated) < len(long_text)
        assert truncated.endswith("...")
    
    def test_validate_summary(self, summarizer):
        """Test summary validation."""
        # Valid summary
        assert summarizer._validate_summary("This is a valid summary")
        
        # Too short
        assert not summarizer._validate_summary("Hi")
        
        # Empty
        assert not summarizer._validate_summary("")
    
    def test_summarize_empty_list(self, summarizer):
        """Test that empty message list raises error."""
        with pytest.raises(ValueError):
            summarizer.summarize([])
    
    def test_summarize_invalid_messages(self, summarizer):
        """Test that invalid messages raise error."""
        with pytest.raises(ValueError):
            summarizer.summarize(["not a message"])


class TestMessageSummary:
    """Test MessageSummary dataclass."""
    
    def test_message_summary_creation(self):
        """Test creating MessageSummary."""
        summary = MessageSummary(
            original_length=100,
            summary_length=50,
            summary_text="Test summary",
            topics=["topic1", "topic2"]
        )
        assert summary.original_length == 100
        assert summary.summary_text == "Test summary"
        assert len(summary.topics) == 2
        assert summary.timestamp is not None
