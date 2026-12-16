"""
AGT-Orchestrator: المنسق الرئيسي
- مجدول يومي (06:00 افتراضي)
- نافذة زمنية (منذ آخر تشغيل ناجح)
- واجهة سطر أوامر (CLI)
- إدارة الحالة (RunState)
"""
from __future__ import annotations
import asyncio
import logging
import signal
import sys
from datetime import datetime, time as dtime, timedelta
from pathlib import Path
from typing import List, Optional, Callable, Awaitable

import click

from .config import get_config
from .models import Email, Classification, Summary, RunConfig, RunState
from .fetcher import Fetcher, GmailFetchError, create_fetcher
from .classifier import Classifier, create_classifier
from .summarizer import Summarizer, create_summarizer
from .writer import Writer, create_writer
from .state import StepStatus
from .logging_conf import setup_logging, new_request_id, get_request_id

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    AGT-Orchestrator: ينسق الـ pipeline كاملاً
    - fetch → classify → summarize → write
    - يدير RunState لكل تشغيل
    - يدعم التشغيل المجدول واليدوي
    """

    def __init__(
        self,
        fetcher: Optional[Fetcher] = None,
        classifier: Optional[Classifier] = None,
        summarizer: Optional[Summarizer] = None,
        writer: Optional[Writer] = None,
        config: Optional[RunConfig] = None,
    ):
        self.fetcher = fetcher or create_fetcher()
        self.classifier = classifier or create_classifier()
        self.summarizer = summarizer or create_summarizer()
        self.writer = writer or create_writer()
        self.config = config or RunConfig(date=datetime.utcnow().strftime("%Y-%m-%d"))
        self._running = False
        self._shutdown_event = asyncio.Event()

    async def run_once(self, run_config: Optional[RunConfig] = None) -> RunState:
        """يشغل пайپلاين كاملاً مرة واحدة."""
        cfg = run_config or self.config
        run_id = new_request_id()
        date_str = cfg.date

        state = RunState(run_id=run_id, date=date_str)
        state.overall_status = StepStatus.RUNNING

        logger.info(
            "Pipeline started",
            extra={"run_id": run_id, "date": date_str, "request_id": run_id}
        )

        try:
            # Step 1: Fetch
            step_fetch = state.add_step("fetch")
            step_fetch.start()
            try:
                emails = self.fetcher.fetch_emails(
                    max_results=cfg.max_emails or get_config().limits.max_emails_per_run
                )
                step_fetch.succeed(output={"count": len(emails)})
                logger.info("Fetch step done", extra={"count": len(emails), "request_id": run_id})
            except GmailFetchError as e:
                step_fetch.fail(str(e))
                state.mark_failed(f"Fetch failed: {e}")
                return state
            except Exception as e:
                step_fetch.fail(f"Unexpected fetch error: {e}")
                state.mark_failed(f"Fetch failed: {e}")
                return state

            if not emails:
                logger.info("No emails found", extra={"request_id": run_id})
                state.mark_success("No emails to process", "")
                return state

            # Step 2: Classify
            step_classify = state.add_step("classify")
            step_classify.start()
            try:
                classifications = self.classifier.classify_batch(emails)
                step_classify.succeed(output={"count": len(classifications)})
            except Exception as e:
                step_classify.fail(str(e))
                state.mark_failed(f"Classify failed: {e}")
                return state

            # Filter only important/non-spam for summarization
            to_summarize = []
            for email, cls in zip(emails, classifications):
                if cls.category != cls.category.SPAM:
                    to_summarize.append((email, cls))
                else:
                    logger.debug("Skipping spam", extra={"email_id": email.id, "request_id": run_id})

            # Step 3: Summarize
            step_summarize = state.add_step("summarize")
            step_summarize.start()
            summaries: List[Summary] = []
            summarization_results = []

            try:
                for email, cls in to_summarize:
                    result = await self.summarizer.summarize(email, cls)
                    summarization_results.append(result)
                    if result.summary:
                        summaries.append(result.summary)
                    elif result.error:
                        logger.warning(
                            "Summarization failed for email",
                            extra={"email_id": email.id, "error": result.error, "request_id": run_id}
                        )

                step_summarize.succeed(
                    output={
                        "processed": len(summarization_results),
                        "successful": len(summaries),
                        "failed": len([r for r in summarization_results if r.error]),
                    }
                )
            except Exception as e:
                step_summarize.fail(str(e))
                state.mark_failed(f"Summarize failed: {e}")
                return state

            # Step 4: Write
            step_write = state.add_step("write")
            step_write.start()
            try:
                write_results = self.writer.write_batch(summaries, date_str)
                successful = [r for r in write_results if not r.error]
                step_write.succeed(
                    output={
                        "attempted": len(write_results),
                        "successful": len(successful),
                        "output_dir": str(self.writer.output_dir / "daily" / date_str),
                    }
                )
            except Exception as e:
                step_write.fail(str(e))
                state.mark_failed(f"Write failed: {e}")
                return state

            # Success
            output_dir = str(self.writer.output_dir / "daily" / date_str)
            summary_msg = f"Processed {len(emails)} emails, summarized {len(summaries)}, written {len(successful)}"
            state.mark_success(summary_msg, output_dir)

            logger.info(
                "Pipeline completed",
                extra={
                    "run_id": run_id,
                    "emails": len(emails),
                    "summarized": len(summaries),
                    "written": len(successful),
                    "request_id": run_id
                }
            )
            return state

        finally:
            await self.summarizer.close()

    def run_sync(self, run_config: Optional[RunConfig] = None) -> RunState:
        """Synchronous wrapper for CLI."""
        return asyncio.run(self.run_once(run_config))

    # --- Scheduler ---

    async def run_scheduler(self, run_time: dtime = dtime(6, 0)) -> None:
        """يشغل المجدول اليومي."""
        self._running = True
        logger.info(f"Scheduler started, daily at {run_time.strftime('%H:%M')}")

        # Handle shutdown signals
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.add_signal_handler(sig, self._shutdown)
            except NotImplementedError:
                pass  # Windows

        while self._running:
            now = datetime.now()
            target = datetime.combine(now.date(), run_time)
            if now >= target:
                target += timedelta(days=1)

            wait_seconds = (target - now).total_seconds()
            logger.info(f"Next run in {wait_seconds:.0f} seconds", extra={"target": target.isoformat()})

            try:
                await asyncio.wait_for(self._shutdown_event.wait(), timeout=wait_seconds)
            except asyncio.TimeoutError:
                # Time to run
                if not self._running:
                    break

                logger.info("Running scheduled pipeline")
                await self.run_once()

        logger.info("Scheduler stopped")

    def _shutdown(self) -> None:
        logger.info("Shutdown signal received")
        self._running = False
        self._shutdown_event.set()

    # --- Status ---

    def get_last_run_status(self, date_str: Optional[str] = None) -> Optional[dict]:
        """يقرأ حالة آخر تشغيل من ملفات الفهرس."""
        date_str = date_str or datetime.utcnow().strftime("%Y-%m-%d")
        index_file = self.writer.output_dir / "daily" / date_str / "index.json"
        if not index_file.exists():
            return None
        try:
            import json
            entries = json.loads(index_file.read_text(encoding="utf-8"))
            return {
                "date": date_str,
                "count": len(entries),
                "latest": entries[-1] if entries else None,
            }
        except Exception:
            return None


# --- CLI ---

@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def cli(verbose: bool):
    """Gmail Agent - Daily Email Summarizer"""
    setup_logging("DEBUG" if verbose else "INFO")


@cli.command()
@click.option("--date", "-d", default=None, help="Date (YYYY-MM-DD), default today")
@click.option("--max-emails", "-m", type=int, default=None, help="Max emails to fetch")
@click.option("--dry-run", is_flag=True, help="Fetch and classify only, no summarization/write")
def run(date: Optional[str], max_emails: Optional[int], dry_run: bool):
    """Run pipeline once manually."""
    cfg = RunConfig(
        date=date or datetime.utcnow().strftime("%Y-%m-%d"),
        max_emails=max_emails,
        dry_run=dry_run,
    )
    orch = Orchestrator()
    state = orch.run_sync(cfg)

    if state.overall_status == StepStatus.SUCCESS:
        click.secho(f"✅ {state.summary}", fg="green")
        click.echo(f"Output: {state.output_dir}")
    else:
        click.secho(f"❌ Failed: {state.errors}", fg="red")
        sys.exit(1)


@cli.command()
@click.option("--time", "-t", default="06:00", help="Daily run time (HH:MM)")
def schedule(time: str):
    """Run daily scheduler."""
    try:
        h, m = map(int, time.split(":"))
        run_time = dtime(h, m)
    except ValueError:
        click.secho("Invalid time format. Use HH:MM", fg="red")
        sys.exit(1)

    orch = Orchestrator()
    try:
        asyncio.run(orch.run_scheduler(run_time))
    except KeyboardInterrupt:
        pass


@cli.command()
@click.option("--date", "-d", default=None, help="Date (YYYY-MM-DD)")
def status(date: Optional[str]):
    """Show last run status."""
    orch = Orchestrator()
    st = orch.get_last_run_status(date)
    if st:
        click.secho(f"📅 Date: {st['date']}", fg="blue")
        click.secho(f"📧 Emails processed: {st['count']}", fg="green")
        if st["latest"]:
            click.echo(f"Latest: {st['latest']['email_id']} ({st['latest']['category']})")
    else:
        click.secho("No runs found for this date", fg="yellow")


@cli.command()
def config():
    """Show current configuration."""
    cfg = get_config()
    click.echo("Ollama:")
    click.echo(f"  Host: {cfg.ollama.host}")
    click.echo(f"  Model: {cfg.ollama.model}")
    click.echo("Gmail:")
    click.echo(f"  Credentials: {cfg.gmail.credentials_file}")
    click.echo(f"  Token: {cfg.gmail.token_file}")
    click.echo("Paths:")
    click.echo(f"  Output: {cfg.paths.output_dir}")
    click.echo(f"  Important senders: {cfg.paths.important_senders_file}")


@cli.command()
@click.option("--host", "-h", default="0.0.0.0", help="Host to bind")
@click.option("--port", "-p", default=8000, help="Port to bind")
def web(host: str, port: int):
    """Start web UI (FastAPI)."""
    from .web import create_app
    import uvicorn

    app = create_app()
    click.secho(f"Starting web UI on http://{host}:{port}", fg="green")
    uvicorn.run(app, host=host, port=port, log_level="info")


@cli.command()
@click.option("--date", "-d", default=None, help "Date (YYYY-MM-DD)")
def test_fetch(date: Optional[str]):
    """Test Gmail fetch only."""
    fetcher = create_fetcher()
    emails = fetcher.fetch_emails()
    click.secho(f"Fetched {len(emails)} emails", fg="green")
    for e in emails[:5]:
        click.echo(f"  {e.id}: {e.subject[:60]}... (from {e.from_addr})")


if __name__ == "__main__":
    cli()