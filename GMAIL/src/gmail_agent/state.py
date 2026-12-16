"""
حالة التشغيل (RunState) - تتبع نجاح/فشل/تخطي كل خطوة مع الأسباب
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StepResult:
    name: str
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_ms: int = 0
    output: Any = None
    error: Optional[str] = None
    skip_reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def start(self) -> None:
        self.status = StepStatus.RUNNING
        self.started_at = datetime.utcnow()

    def succeed(self, output: Any = None, **metadata) -> None:
        self.status = StepStatus.SUCCESS
        self.finished_at = datetime.utcnow()
        if self.started_at:
            self.duration_ms = int((self.finished_at - self.started_at).total_seconds() * 1000)
        self.output = output
        self.metadata.update(metadata)

    def fail(self, error: str, **metadata) -> None:
        self.status = StepStatus.FAILED
        self.finished_at = datetime.utcnow()
        if self.started_at:
            self.duration_ms = int((self.finished_at - self.started_at).total_seconds() * 1000)
        self.error = error
        self.metadata.update(metadata)

    def skip(self, reason: str, **metadata) -> None:
        self.status = StepStatus.SKIPPED
        self.finished_at = datetime.utcnow()
        if self.started_at:
            self.duration_ms = int((self.finished_at - self.started_at).total_seconds() * 1000)
        self.skip_reason = reason
        self.metadata.update(metadata)


@dataclass
class RunState:
    run_id: str
    date: str
    started_at: datetime = field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = None
    steps: List[StepResult] = field(default_factory=list)
    overall_status: StepStatus = StepStatus.PENDING
    summary: Optional[str] = None
    output_dir: Optional[str] = None
    errors: List[str] = field(default_factory=list)

    def add_step(self, name: str) -> StepResult:
        step = StepResult(name=name)
        self.steps.append(step)
        return step

    def get_step(self, name: str) -> Optional[StepResult]:
        for s in self.steps:
            if s.name == name:
                return s
        return None

    def mark_failed(self, error: str) -> None:
        self.overall_status = StepStatus.FAILED
        self.finished_at = datetime.utcnow()
        self.errors.append(error)

    def mark_success(self, summary: str, output_dir: str) -> None:
        self.overall_status = StepStatus.SUCCESS
        self.finished_at = datetime.utcnow()
        self.summary = summary
        self.output_dir = output_dir

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "date": self.date,
            "started_at": self.started_at.isoformat() + "Z",
            "finished_at": self.finished_at.isoformat() + "Z" if self.finished_at else None,
            "overall_status": self.overall_status.value,
            "summary": self.summary,
            "output_dir": self.output_dir,
            "errors": self.errors,
            "steps": [
                {
                    "name": s.name,
                    "status": s.status.value,
                    "started_at": s.started_at.isoformat() + "Z" if s.started_at else None,
                    "finished_at": s.finished_at.isoformat() + "Z" if s.finished_at else None,
                    "duration_ms": s.duration_ms,
                    "output": s.output,
                    "error": s.error,
                    "skip_reason": s.skip_reason,
                    "metadata": s.metadata,
                }
                for s in self.steps
            ],
        }