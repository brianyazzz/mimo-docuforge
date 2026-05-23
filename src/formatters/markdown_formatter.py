"""Markdown output formatter with sidebar navigation."""
from __future__ import annotations
from pathlib import Path
from ..models import GeneratedDoc


class MarkdownFormatter:
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)

    def write(self, doc: GeneratedDoc) -> str:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / doc.file_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(doc.content)
        return str(path)

    def write_sidebar(self, docs: list[GeneratedDoc]) -> str:
        lines = ["# Documentation
"]
        for doc in docs:
            lines.append(f"- [{doc.title}]({doc.file_path})")
        path = self.output_dir / "SUMMARY.md"
        path.write_text("
".join(lines))
        return str(path)
