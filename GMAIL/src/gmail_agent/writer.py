"""
AGT-Writer + TL-FileWrite
يكتب الملخصات كملفات JSON و Markdown مع فهارس يومية
"""
from __future__ import annotations
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .models import Summary, WriteResult
from .logging_conf import get_request_id

logger = logging.getLogger(__name__)


class Writer:
    """
    AGT-Writer: وكيل الكتابة
    TL-FileWrite: كتابة الملفات على القرص
    - JSON لكل ملخص
    - Markdown مقروء بشرياً
    - فهرس يومي (index.json, index.md)
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir or get_config().paths.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "daily").mkdir(exist_ok=True)

    def write(self, summary: Summary, date_str: Optional[str] = None) -> WriteResult:
        """يكتب ملخص واحد."""
        request_id = get_request_id()
        date_str = date_str or datetime.utcnow().strftime("%Y-%m-%d")
        daily_dir = self.output_dir / "daily" / date_str
        daily_dir.mkdir(parents=True, exist_ok=True)

        base_name = f"{summary.email_id}"
        json_path = daily_dir / f"{base_name}.json"
        md_path = daily_dir / f"{base_name}.md"

        try:
            # Write JSON
            json_data = {
                "email_id": summary.email_id,
                "category": summary.category.value,
                "summary": summary.summary_text,
                "key_points": summary.key_points,
                "action_items": summary.action_items,
                "word_count": summary.word_count,
                "generated_at": datetime.utcnow().isoformat() + "Z",
            }
            json_path.write_text(json.dumps(json_data, ensure_ascii=False, indent=2), encoding="utf-8")

            # Write Markdown
            md_content = self._render_markdown(summary, json_data["generated_at"])
            md_path.write_text(md_content, encoding="utf-8")

            # Update daily index
            self._update_daily_index(date_str, summary, json_path, md_path)

            logger.info(
                "Summary written",
                extra={
                    "email_id": summary.email_id,
                    "json": str(json_path),
                    "md": str(md_path),
                    "request_id": request_id
                }
            )

            return WriteResult(
                email_id=summary.email_id,
                json_path=str(json_path),
                md_path=str(md_path),
                index_updated=True,
            )

        except Exception as e:
            logger.error(
                "Write failed",
                extra={"email_id": summary.email_id, "error": str(e), "request_id": request_id}
            )
            return WriteResult(
                email_id=summary.email_id,
                error=str(e),
            )

    def write_batch(self, summaries: List[Summary], date_str: Optional[str] = None) -> List[WriteResult]:
        return [self.write(s, date_str) for s in summaries]

    def _render_markdown(self, summary: Summary, generated_at: str) -> str:
        lines = [
            f"# ملخص الرسالة: {summary.email_id}",
            f"**التصنيف:** {summary.category.value}",
            f"**عدد الكلمات:** {summary.word_count}",
            f"**تاريخ الإنشاء:** {generated_at}",
            "",
            "## الملخص",
            summary.summary_text,
            "",
        ]

        if summary.key_points:
            lines.append("## النقاط الرئيسية")
            for pt in summary.key_points:
                lines.append(f"- {pt}")
            lines.append("")

        if summary.action_items:
            lines.append("## إجراءات مطلوبة")
            for act in summary.action_items:
                lines.append(f"- [ ] {act}")
            lines.append("")

        lines.append("---")
        lines.append("*تم إنشاؤه تلقائياً بواسطة Gmail Agent*")
        return "
".join(lines)

    def _update_daily_index(
        self,
        date_str: str,
        summary: Summary,
        json_path: Path,
        md_path: Path
    ) -> None:
        """يحدث الفهرس اليومي (JSON و Markdown)."""
        index_json = self.output_dir / "daily" / date_str / "index.json"
        index_md = self.output_dir / "daily" / date_str / "index.md"

        # Load existing
        entries = []
        if index_json.exists():
            try:
                entries = json.loads(index_json.read_text(encoding="utf-8"))
            except Exception:
                entries = []

        # Add new entry
        entry = {
            "email_id": summary.email_id,
            "category": summary.category.value,
            "word_count": summary.word_count,
            "json_file": json_path.name,
            "md_file": md_path.name,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
        entries.append(entry)

        # Write JSON index
        index_json.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")

        # Write MD index
        md_lines = [
            f"# فهرس الملخصات - {date_str}",
            f"**إجمالي الرسائل:** {len(entries)}",
            "",
            "| # | الرسالة | التصنيف | الكلمات | ملف JSON | ملف MD |",
            "|---|---------|---------|---------|----------|--------|",
        ]
        for i, e in enumerate(entries, 1):
            md_lines.append(
                f"| {i} | {e['email_id']} | {e['category']} | {e['word_count']} | "
                f"[{e['json_file']}]({e['json_file']}) | [{e['md_file']}]({e['md_file']}) |"
            )
        index_md.write_text("
".join(md_lines), encoding="utf-8")

    def get_latest_summaries(self, limit: int = 10) -> List[dict]:
        """يقرأ آخر الملخصات من الفهارس (للويب)."""
        all_entries = []
        daily_root = self.output_dir / "daily"
        if not daily_root.exists():
            return []

        for date_dir in sorted(daily_root.iterdir(), reverse=True):
            index_file = date_dir / "index.json"
            if index_file.exists():
                try:
                    entries = json.loads(index_file.read_text(encoding="utf-8"))
                    for e in entries:
                        e["date"] = date_dir.name
                    all_entries.extend(entries)
                except Exception:
                    continue

        # Sort by generated_at desc
        all_entries.sort(key=lambda x: x.get("generated_at", ""), reverse=True)
        return all_entries[:limit]


def create_writer(output_dir: Optional[str] = None) -> Writer:
    return Writer(output_dir)