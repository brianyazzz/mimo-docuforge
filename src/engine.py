"""Main DocuForge engine."""
from __future__ import annotations
import logging
from pathlib import Path

from .config import DocuForgeConfig
from .mimo_client import MiMoClient
from .scanners.codebase_scanner import CodebaseScanner
from .generators.doc_generator import DocGenerator
from .formatters.markdown_formatter import MarkdownFormatter
from .publishers.site_publisher import SitePublisher
from .models import DocType

logger = logging.getLogger(__name__)


class DocuForgeEngine:
    def __init__(self, config: DocuForgeConfig):
        self.config = config
        self.client = MiMoClient(config.mimo)
        self.scanner = CodebaseScanner(config.scanner)
        self.generator = DocGenerator(self.client, config.generator)
        self.formatter = MarkdownFormatter(config.output.output_dir)
        self.publisher = SitePublisher(config.output.output_dir)

    def forge(self, project_root: str | None = None) -> dict:
        root = project_root or self.config.project_root
        logger.info(f"Scanning {root}...")
        analysis = self.scanner.scan(root)
        logger.info(f"Scanned {len(analysis.files)} files, {analysis.total_loc} LOC, {len(analysis.languages)} languages")

        logger.info("Generating documentation...")
        docs = self.generator.generate_all(analysis)

        # Also generate per-module docs for key files
        key_files = [f for f in analysis.files if f.functions or f.classes]
        for f in key_files[:10]:
            try:
                doc = self.generator.generate_file_doc(f)
                docs.append(doc)
            except Exception as e:
                logger.warning(f"Failed to doc {f.path}: {e}")

        logger.info(f"Writing {len(docs)} documents...")
        paths = []
        for doc in docs:
            p = self.formatter.write(doc)
            paths.append(p)
            logger.info(f"  Written: {p}")

        sidebar = self.formatter.write_sidebar(docs)
        site = self.publisher.publish(Path(root).name, docs)

        return {
            "files_scanned": len(analysis.files),
            "total_loc": analysis.total_loc,
            "languages": analysis.languages,
            "docs_generated": len(docs),
            "output_dir": self.config.output.output_dir,
            "site": site,
            "sidebar": sidebar,
            "token_usage": self.client.usage.summary(),
            "doc_list": [d.file_path for d in docs],
        }
