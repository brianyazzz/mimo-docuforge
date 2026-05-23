"""Core data models for DocuForge."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from pathlib import Path


class Language(str, Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    GO = "go"
    RUST = "rust"
    JAVA = "java"
    CPP = "cpp"
    UNKNOWN = "unknown"


class DocType(str, Enum):
    API_REFERENCE = "api_reference"
    ARCHITECTURE = "architecture"
    README = "readme"
    CHANGELOG = "changelog"
    MIGRATION_GUIDE = "migration_guide"
    TUTORIAL = "tutorial"
    MODULE_DOC = "module_doc"


@dataclass
class FunctionInfo:
    name: str
    params: list[str]
    return_type: Optional[str]
    docstring: Optional[str]
    line_start: int
    line_end: int
    is_async: bool = False
    decorators: list[str] = field(default_factory=list)
    complexity: int = 0


@dataclass
class ClassInfo:
    name: str
    bases: list[str]
    methods: list[FunctionInfo]
    attributes: list[str]
    docstring: Optional[str]
    line_start: int
    line_end: int


@dataclass
class FileAnalysis:
    path: Path
    language: Language
    functions: list[FunctionInfo]
    classes: list[ClassInfo]
    imports: list[str]
    exports: list[str]
    lines_of_code: int
    docstring: Optional[str]
    tokens_used: int = 0


@dataclass
class ProjectAnalysis:
    root: Path
    files: list[FileAnalysis]
    total_loc: int
    languages: dict[str, int]
    entry_points: list[str]
    dependencies: list[str]
    structure: dict  # directory tree
    total_tokens: int = 0


@dataclass
class GeneratedDoc:
    doc_type: DocType
    title: str
    content: str
    file_path: str
    tokens_used: int
    source_files: list[str] = field(default_factory=list)
