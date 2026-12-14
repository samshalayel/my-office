"""Data models for GMAIL agent system."""
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class RawMessage:
    """Raw email message from Gmail API."""
    message_id: str
    thread_id: str
    subject: str
    from_email: str
    from_name: str
    date_iso: str
    body_text: str
    body_html: Optional[str] = None
    snippet: str = ""


@dataclass
class ClassifiedMessage:
    """Email message with classification."""
    message_id: str
    subject: str
    from_email: str
    from_name: str
    date_iso: str
    body_text: str
    importance: str  # 'high' | 'medium' | 'low'
    matched_rule: str  # 'explicit_sender' | 'keyword' | 'default'
    topic_hint: str  # "فواتير" | "اجتماعات" | "متابعة" | "أخرى"


@dataclass
class MessageSummary:
    """Summary of classified message."""
    message_id: str
    subject: str
    from_email: str
    from_name: str
    date_iso: str
    summary_ar: str
    importance: str  # 'high' | 'medium' | 'low'
    topic_hint: str


@dataclass
class ErrorInfo:
    """Error information."""
    step: str  # 'AGT-1' | 'AGT-2' | ... | 'TL-4'
    error_type: str
    message: str
    timestamp: str
    recoverable: bool


@dataclass
class RunState:
    """State passed through the pipeline."""
    run_id: str
    started_at: str
    raw_messages: List[RawMessage]
    classified_messages: List[ClassifiedMessage]
    summaries: List[MessageSummary]
    output_path: str
    errors: List[ErrorInfo]
