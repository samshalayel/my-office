"""
نماذج البيانات (Pydantic) - العقود بين الوكلاء
"""
from __future__ import annotations
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class Category(str, Enum):
    IMPORTANT = "important"
    NEWSLETTER = "newsletter"
    PROMOTION = "promotion"
    SOCIAL = "social"
    TRANSACTIONAL = "transactional"
    SPAM = "spam"
    OTHER = "other"


class EmailSource(BaseModel):
    """Raw email from Gmail API (TB-GmailRaw) - untrusted content."""
    id: str
    thread_id: str
    label_ids: List[str] = []
    snippet: str = ""
    payload: Dict[str, Any] = {}
    raw_headers: Dict[str, str] = {}
    internal_date: Optional[str] = None


class Email(BaseModel):
    """Clean email model after fetcher processing."""
    id: str
    thread_id: str
    from_addr: str
    to_addrs: List[str] = []
    cc_addrs: List[str] = []
    subject: str
    date: datetime
    body_text: str = ""
    body_html: str = ""
    labels: List[str] = []
    snippet: str = ""
    size_estimate: int = 0

    @property
    def sender_domain(self) -> str:
        if "@" in self.from_addr:
            return self.from_addr.split("@")[-1].strip(">").lower()
        return ""

    @property
    def is_from_important_sender(self) -> bool:
        # Will be set by classifier
        return getattr(self, "_important", False)

    def mark_important(self) -> None:
        self._important = True


class Classification(BaseModel):
    email_id: str
    category: Category
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = ""
    is_important_sender: bool = False
    sender_domain: str = ""

    @validator("confidence")
    def confidence_range(cls, v):
        return max(0.0, min(1.0, v))


class Summary(BaseModel):
    email_id: str
    category: Category
    summary_text: str = Field(max_length=400)
    key_points: List[str] = []
    action_items: List[str] = []
    word_count: int = 0

    @validator("summary_text")
    def count_words(cls, v):
        return v

    def __init__(self, **data):
        super().__init__(**data)
        if self.summary_text:
            self.word_count = len(self.summary_text.split())


class OllamaConfig(BaseModel):
    host: str = "http://localhost:11434"
    model: str = "llama3.1:8b"
    timeout_sec: int = 60
    max_tokens: int = 512
    temperature: float = 0.3


class GmailConfig(BaseModel):
    credentials_file: str
    token_file: str
    scopes: List[str] = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.modify"
    ]
    max_results_per_query: int = 100
    query: str = "newer_than:1d"


class PathsConfig(BaseModel):
    output_dir: str = "./summaries"
    important_senders_file: str = "./config/important-senders.txt"
    logs_dir: str = "./logs"


class LimitsConfig(BaseModel):
    max_emails_per_run: int = 50
    max_summary_chars: int = 400
    max_body_chars_for_llm: int = 8000
    ollama_timeout_sec: int = 60
    fetch_timeout_sec: int = 30


class Chunk(BaseModel):
    """Text chunk for summarization."""
    text: str
    start_char: int
    end_char: int
    token_estimate: int = 0


class SummarizationResult(BaseModel):
    email_id: str
    summary: Optional[Summary] = None
    error: Optional[str] = None
    chunks_processed: int = 0
    tokens_used: int = 0


class WriteResult(BaseModel):
    email_id: str
    json_path: Optional[str] = None
    md_path: Optional[str] = None
    index_updated: bool = False
    error: Optional[str] = None


class RunConfig(BaseModel):
    date: str
    max_emails: Optional[int] = None
    dry_run: bool = False
    output_dir: Optional[str] = None