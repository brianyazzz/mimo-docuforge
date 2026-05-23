"""AI-powered documentation generator using MiMo."""
from __future__ import annotations
import logging
from typing import Optional

from ..models import ProjectAnalysis, GeneratedDoc, DocType, FileAnalysis
from ..mimo_client import MiMoClient
from ..config import GeneratorConfig

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are MiMo DocuForge, an expert technical documentation writer.
Generate clear, comprehensive, and well-structured documentation.

Rules:
- Use markdown formatting
- Include code examples when relevant
- Be precise and technical but accessible
- Include type hints and parameter descriptions
- Add usage examples for public APIs
- Reference MITRE/industry standards when applicable
"""

DOC_PROMPTS = {
    DocType.API_REFERENCE: """Generate a complete API reference documentation for this codebase.
Include all public functions, classes, and their parameters with types.
Format: function signature, parameters table, return type, usage example.
Group by module/file.""",

    DocType.ARCHITECTURE: """Generate an architecture documentation covering:
1. High-level system overview
2. Component relationships and data flow
3. Design patterns used
4. Key architectural decisions
5. Directory structure explanation
Include a text-based architecture diagram.""",

    DocType.README: """Generate a comprehensive README.md including:
1. Project title and description
2. Features list
3. Installation instructions
4. Quick start / usage examples
5. Configuration options
6. API overview
7. Contributing guidelines
8. License""",

    DocType.MODULE_DOC: """Generate detailed module documentation covering:
1. Module purpose and responsibility
2. Public interface (classes, functions)
3. Internal architecture
4. Dependencies and relationships
5. Usage patterns and examples""",

    DocType.MIGRATION_GUIDE: """Generate a migration guide covering:
1. Breaking changes from previous version
2. Step-by-step migration instructions
3. Code transformation examples
4. Common pitfalls and solutions""",

    DocType.TUTORIAL: """Generate a step-by-step tutorial covering:
1. Prerequisites and setup
2. Basic usage walkthrough
3. Advanced features
4. Real-world example project
5. Troubleshooting common issues""",
}


class DocGenerator:
    def __init__(self, client: MiMoClient, config: GeneratorConfig):
        self.client = client
        self.config = config

    def generate_all(self, analysis: ProjectAnalysis) -> list[GeneratedDoc]:
        docs = []
        for dt_str in self.config.doc_types:
            try:
                dt = DocType(dt_str)
                doc = self.generate(analysis, dt)
                docs.append(doc)
                logger.info(f"Generated {dt.value}: {len(doc.content)} chars, {doc.tokens_used} tokens")
            except Exception as e:
                logger.error(f"Failed to generate {dt_str}: {e}")
        return docs

    def generate(self, analysis: ProjectAnalysis, doc_type: DocType) -> GeneratedDoc:
        context = self._build_context(analysis)
        prompt = DOC_PROMPTS.get(doc_type, "Generate documentation for this codebase.")
        full_prompt = f"{prompt}

Project: {analysis.root.name}
Total LOC: {analysis.total_loc}
Languages: {analysis.languages}

{context}"

        content = self.client.generate(SYSTEM_PROMPT, full_prompt)

        filenames = {
            DocType.API_REFERENCE: "api-reference.md",
            DocType.ARCHITECTURE: "architecture.md",
            DocType.README: "README.md",
            DocType.MODULE_DOC: "modules.md",
            DocType.MIGRATION_GUIDE: "migration-guide.md",
            DocType.TUTORIAL: "tutorial.md",
            DocType.CHANGELOG: "CHANGELOG.md",
        }

        return GeneratedDoc(
            doc_type=doc_type,
            title=doc_type.value.replace("_", " ").title(),
            content=content,
            file_path=filenames.get(doc_type, f"{doc_type.value}.md"),
            tokens_used=self.client.usage.total_tokens,
            source_files=[str(f.path) for f in analysis.files[:20]],
        )

    def generate_file_doc(self, file_analysis: FileAnalysis) -> GeneratedDoc:
        context = f"File: {file_analysis.path}
Language: {file_analysis.language.value}
LOC: {file_analysis.lines_of_code}
"
        context += f"Functions: {[f.name for f in file_analysis.functions]}
"
        context += f"Classes: {[c.name for c in file_analysis.classes]}
"
        if file_analysis.docstring:
            context += f"Docstring: {file_analysis.docstring[:200]}
"

        content = self.client.generate(SYSTEM_PROMPT, f"Generate detailed documentation for this module:
{context}")
        return GeneratedDoc(
            doc_type=DocType.MODULE_DOC,
            title=f"Module: {file_analysis.path}",
            content=content,
            file_path=f"{file_analysis.path}.md",
            tokens_used=self.client.usage.total_tokens,
            source_files=[str(file_analysis.path)],
        )

    def _build_context(self, analysis: ProjectAnalysis) -> str:
        parts = []
        parts.append(f"Entry points: {analysis.entry_points}")
        parts.append(f"Dependencies: {analysis.dependencies}")
        parts.append("")
        for f in analysis.files[:self.config.max_context_files]:
            sig = f"[{f.language.value}] {f.path} ({f.lines_of_code} LOC)"
            if f.functions:
                sig += f"
  Functions: {', '.join(fn.name for fn in f.functions)}"
            if f.classes:
                sig += f"
  Classes: {', '.join(c.name for c in f.classes)}"
            if f.docstring:
                sig += f"
  Doc: {f.docstring[:150]}"
            parts.append(sig)
        return "
".join(parts)
