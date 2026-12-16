"""
إدارة الإعدادات - يحمل config.yaml و important-senders.txt
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional
import yaml
from pydantic import BaseModel, Field, validator
from .models import OllamaConfig, GmailConfig, PathsConfig, LimitsConfig


class AppConfig(BaseModel):
    ollama: OllamaConfig
    gmail: GmailConfig
    paths: PathsConfig
    limits: LimitsConfig

    @classmethod
    def load(cls, config_dir: Optional[Path] = None) -> "AppConfig":
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "config"
        config_path = config_dir / "config.yaml"
        senders_path = config_dir / "important-senders.txt"

        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # Load important senders
        important_senders = []
        if senders_path.exists():
            with open(senders_path, "r", encoding="utf-8") as f:
                important_senders = [
                    line.strip() for line in f
                    if line.strip() and not line.startswith("#")
                ]

        # Inject senders into paths config
        if "paths" not in data:
            data["paths"] = {}
        data["paths"]["important_senders_file"] = str(senders_path)

        # Override with env vars
        if "ollama" in data:
            data["ollama"]["host"] = os.getenv("OLLAMA_HOST", data["ollama"].get("host", "http://localhost:11434"))
            data["ollama"]["model"] = os.getenv("OLLAMA_MODEL", data["ollama"].get("model", "llama3.1:8b"))

        if "gmail" in data:
            data["gmail"]["credentials_file"] = os.getenv(
                "GMAIL_CREDS_FILE",
                data["gmail"].get("credentials_file", str(config_dir / "client_secret.json"))
            )
            data["gmail"]["token_file"] = os.getenv(
                "GMAIL_TOKEN_FILE",
                data["gmail"].get("token_file", str(config_dir / "token.json"))
            )

        return cls(**data)


def get_config() -> AppConfig:
    """Singleton config loader."""
    if not hasattr(get_config, "_instance"):
        get_config._instance = AppConfig.load()
    return get_config._instance