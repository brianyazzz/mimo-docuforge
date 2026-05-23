"""Configuration management."""
from __future__ import annotations
import os
import yaml
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class MiMoConfig:
    api_key: str = ""
    base_url: str = "https://api.mimo.xiaomi.com/v1"
    model: str = "mimo-v2.5-pro"
    max_tokens: int = 8192
    temperature: float = 0.2
    requests_per_minute: int = 60


@dataclass
class ScannerConfig:
    ignore_patterns: list[str] = field(default_factory=lambda: [
        "node_modules", ".git", "__pycache__", ".venv", "venv",
        "dist", "build", ".eggs", "*.pyc", ".tox",
    ])
    max_file_size_kb: int = 500
    include_hidden: bool = False


@dataclass
class GeneratorConfig:
    doc_types: list[str] = field(default_factory=lambda: [
        "api_reference", "architecture", "readme", "module_doc",
    ])
    include_examples: bool = True
    include_diagrams: bool = True
    max_context_files: int = 50
    chunk_large_files: bool = True
    chunk_size_tokens: int = 3000


@dataclass
class OutputConfig:
    format: str = "markdown"  # markdown, html, rst
    output_dir: str = "./docs"
    sidebar: bool = True
    search: bool = True


@dataclass
class DocuForgeConfig:
    mimo: MiMoConfig = field(default_factory=MiMoConfig)
    scanner: ScannerConfig = field(default_factory=ScannerConfig)
    generator: GeneratorConfig = field(default_factory=GeneratorConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    project_root: str = "."
    verbose: bool = False

    @classmethod
    def from_yaml(cls, path: str) -> "DocuForgeConfig":
        p = Path(path)
        if not p.exists():
            return cls()
        with open(p) as f:
            data = yaml.safe_load(f) or {}
        cfg = cls()
        for section in ("mimo", "scanner", "generator", "output"):
            if section in data:
                sub = getattr(cfg, section)
                for k, v in data[section].items():
                    if hasattr(sub, k):
                        setattr(sub, k, v)
        for k in ("project_root", "verbose"):
            if k in data:
                setattr(cfg, k, data[k])
        cfg.mimo.api_key = cfg.mimo.api_key or os.environ.get("MIMO_API_KEY", "")
        return cfg
