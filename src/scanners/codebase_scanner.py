"""Codebase scanner — parses files and extracts structure."""
from __future__ import annotations
import os
import re
import ast
import logging
from pathlib import Path
from typing import Optional

from ..models import FileAnalysis, ProjectAnalysis, FunctionInfo, ClassInfo, Language
from ..config import ScannerConfig

logger = logging.getLogger(__name__)

EXT_MAP = {
    ".py": Language.PYTHON, ".js": Language.JAVASCRIPT, ".ts": Language.TYPESCRIPT,
    ".go": Language.GO, ".rs": Language.RUST, ".java": Language.JAVA,
    ".cpp": Language.CPP, ".cc": Language.CPP, ".cxx": Language.CPP,
    ".h": Language.CPP, ".hpp": Language.CPP,
}

SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "dist", "build",
             ".eggs", ".tox", ".mypy_cache", ".ruff_cache", ".pytest_cache"}


class CodebaseScanner:
    def __init__(self, config: ScannerConfig):
        self.config = config

    def scan(self, root: str | Path) -> ProjectAnalysis:
        root = Path(root).resolve()
        files: list[FileAnalysis] = []
        lang_counts: dict[str, int] = {}
        total_loc = 0

        for path in self._walk(root):
            ext = path.suffix.lower()
            lang = EXT_MAP.get(ext)
            if not lang:
                continue
            try:
                analysis = self._analyze_file(path, lang, root)
                files.append(analysis)
                lang_counts[lang.value] = lang_counts.get(lang.value, 0) + analysis.lines_of_code
                total_loc += analysis.lines_of_code
            except Exception as e:
                logger.warning(f"Failed to analyze {path}: {e}")

        deps = self._find_dependencies(root)
        entry_points = self._find_entry_points(root, files)
        structure = self._build_tree(root)

        return ProjectAnalysis(
            root=root, files=files, total_loc=total_loc,
            languages=lang_counts, entry_points=entry_points,
            dependencies=deps, structure=structure,
        )

    def _walk(self, root: Path):
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            for f in filenames:
                p = Path(dirpath) / f
                if p.stat().st_size <= self.config.max_file_size_kb * 1024:
                    yield p

    def _analyze_file(self, path: Path, lang: Language, root: Path) -> FileAnalysis:
        content = path.read_text(errors="replace")
        lines = content.splitlines()
        loc = len([l for l in lines if l.strip() and not l.strip().startswith("#")])

        funcs, classes, imports, exports = [], [], [], []
        docstring = None

        if lang == Language.PYTHON:
            funcs, classes, imports, docstring = self._parse_python(content)

        return FileAnalysis(
            path=path.relative_to(root), language=lang,
            functions=funcs, classes=classes, imports=imports,
            exports=exports, lines_of_code=loc, docstring=docstring,
        )

    def _parse_python(self, content: str):
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return [], [], [], None

        docstring = ast.get_docstring(tree)
        funcs, classes, imports = [], [], []

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                funcs.append(FunctionInfo(
                    name=node.name,
                    params=[a.arg for a in node.args.args],
                    return_type=ast.dump(node.returns) if node.returns else None,
                    docstring=ast.get_docstring(node),
                    line_start=node.lineno, line_end=node.end_lineno or node.lineno,
                    is_async=isinstance(node, ast.AsyncFunctionDef),
                    decorators=[ast.dump(d) for d in node.decorator_list],
                ))
            elif isinstance(node, ast.ClassDef):
                methods = []
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods.append(FunctionInfo(
                            name=item.name, params=[a.arg for a in item.args.args],
                            return_type=None, docstring=ast.get_docstring(item),
                            line_start=item.lineno, line_end=item.end_lineno or item.lineno,
                            is_async=isinstance(item, ast.AsyncFunctionDef),
                        ))
                classes.append(ClassInfo(
                    name=node.name, bases=[ast.dump(b) for b in node.bases],
                    methods=methods, attributes=[], docstring=ast.get_docstring(node),
                    line_start=node.lineno, line_end=node.end_lineno or node.lineno,
                ))
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.Import):
                    imports.extend(a.name for a in node.names)
                else:
                    imports.append(node.module or "")

        return funcs, classes, imports, docstring

    def _find_dependencies(self, root: Path) -> list[str]:
        deps = []
        for name in ("requirements.txt", "pyproject.toml", "package.json", "go.mod", "Cargo.toml"):
            p = root / name
            if p.exists():
                deps.append(name)
        return deps

    def _find_entry_points(self, root: Path, files: list[FileAnalysis]) -> list[str]:
        eps = []
        for f in files:
            if f.path.name in ("main.py", "app.py", "cli.py", "server.py", "index.ts", "main.go"):
                eps.append(str(f.path))
        return eps

    def _build_tree(self, root: Path, max_depth: int = 3) -> dict:
        def _tree(path: Path, depth: int) -> dict:
            if depth >= max_depth:
                return {"name": path.name, "type": "dir", "children": []}
            children = []
            try:
                for item in sorted(path.iterdir()):
                    if item.name.startswith(".") or item.name in SKIP_DIRS:
                        continue
                    if item.is_dir():
                        children.append(_tree(item, depth + 1))
                    else:
                        children.append({"name": item.name, "type": "file"})
            except PermissionError:
                pass
            return {"name": path.name, "type": "dir", "children": children}
        return _tree(root, 0)
