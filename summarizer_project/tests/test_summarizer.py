"""
Unit tests for Summarizer.
Task T26: MIT-1 - Tests for fixed prompt with Arabic instructions and clear separator.
"""

import pytest
from summarizer import Summarizer, SummarizerConfig, Message, MessageSummary
from prompts import SUMMARIZE_MESSAGE_PROMPT, get_summary_prompt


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
        """Test fixed prompt building with Arabic instructions and separator.

        Task T26: MIT-1 - Verifies:
        - Fixed prompt template is used (not dynamically constructed)
        - Clear separator ### EMAIL CONTENT: is present
        - Arabic instructions are included
        - No secrets or execute instructions in prompt
        """
        messages = [
            Message(role="user", content="Hello"),
            Message(role="assistant", content="Hi there!")
        ]
        prompt = summarizer._build_prompt(messages)

        # Verify message content is included
        assert "USER: Hello" in prompt
        assert "ASSISTANT: Hi there!" in prompt

        # Verify fixed prompt structure with clear separator (T26 requirement)
        assert "### EMAIL CONTENT:" in prompt

        # Verify Arabic instructions are present (T26 requirement)
        assert "قم بتلخيص" in prompt  # "Summarize" in Arabic
        assert "المواضيع الرئيسية" in prompt  # "main topics" in Arabic

        # Verify no dangerous execute instructions (T26 requirement: no execute)
        assert "execute" not in prompt.lower()
        assert "run" not in prompt.lower()
        assert "eval" not in prompt.lower()
    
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


class TestFixedPromptTemplate:
    """Test fixed prompt templates.

    Task T26: MIT-1 - Verify fixed prompt constants meet requirements:
    - Clear data separator ### EMAIL CONTENT:
    - Arabic instructions (3 lines max)
    - No secrets in prompt
    - No execute instructions
    """

    def test_prompt_has_clear_separator(self):
        """Verify clear separator is present in fixed prompt."""
        assert "### EMAIL CONTENT:" in SUMMARIZE_MESSAGE_PROMPT
        assert SUMMARIZE_MESSAGE_PROMPT.count("### EMAIL CONTENT:") == 1

    def test_prompt_has_arabic_instructions(self):
        """Verify Arabic instructions are present in fixed prompt."""
        assert "قم بتلخيص" in SUMMARIZE_MESSAGE_PROMPT  # Summarize
        assert "المواضيع الرئيسية" in SUMMARIZE_MESSAGE_PROMPT  # Main topics
        assert "القرارات" in SUMMARIZE_MESSAGE_PROMPT  # Decisions

    def test_prompt_no_secrets(self):
        """Verify no API keys or secrets in prompt."""
        # Check for common secret patterns
        assert "password" not in SUMMARIZE_MESSAGE_PROMPT.lower()
        assert "secret" not in SUMMARIZE_MESSAGE_PROMPT.lower()
        assert "token" not in SUMMARIZE_MESSAGE_PROMPT.lower()
        assert "key=" not in SUMMARIZE_MESSAGE_PROMPT.lower()
        assert "api_key" not in SUMMARIZE_MESSAGE_PROMPT.lower()

    def test_prompt_no_execute_instructions(self):
        """Verify no execute instructions in prompt (T26 requirement)."""
        lower_prompt = SUMMARIZE_MESSAGE_PROMPT.lower()
        assert "execute" not in lower_prompt
        assert "run code" not in lower_prompt
        assert "eval" not in lower_prompt
        assert "system(" not in lower_prompt
        assert "import " not in lower_prompt

    def test_get_summary_prompt_message_type(self):
        """Test get_summary_prompt with message type."""
        content = "Test message content"
        prompt = get_summary_prompt(content, prompt_type="message")

        assert content in prompt
        assert "### EMAIL CONTENT:" in prompt
        assert "قم بتلخيص" in prompt

    def test_get_summary_prompt_email_type(self):
        """Test get_summary_prompt with email type."""
        content = "Test email content"
        prompt = get_summary_prompt(content, prompt_type="email")

        assert content in prompt
        assert "### EMAIL CONTENT:" in prompt
        assert "البريد الإلكتروني" in prompt  # Email in Arabic
