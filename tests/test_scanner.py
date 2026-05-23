"""Tests for codebase scanner."""
import pytest
import tempfile
from pathlib import Path
from src.scanners.codebase_scanner import CodebaseScanner
from src.config import ScannerConfig


@pytest.fixture
def sample_project(tmp_path):
    # Create a sample Python project
    (tmp_path / "main.py").write_text('''
"""Main entry point."""
import os
import sys

def hello(name: str) -> str:
    """Say hello."""
    return f"Hello, {name}!"

class App:
    """Main application."""
    def __init__(self, name: str):
        self.name = name

    def run(self):
        """Run the app."""
        print(hello(self.name))

if __name__ == "__main__":
    App("world").run()
''')
    (tmp_path / "utils.py").write_text('''
def helper():
    pass

class Config:
    DEBUG = True
''')
    (tmp_path / "requirements.txt").write_text("click>=8.0\npydantic>=2.0\n")
    return tmp_path


class TestScanner:
    def test_scans_files(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        assert len(result.files) == 2
        assert result.total_loc > 0

    def test_detects_python(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        assert "python" in result.languages

    def test_finds_functions(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        main_file = next(f for f in result.files if f.path.name == "main.py")
        func_names = [f.name for f in main_file.functions]
        assert "hello" in func_names

    def test_finds_classes(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        main_file = next(f for f in result.files if f.path.name == "main.py")
        class_names = [c.name for c in main_file.classes]
        assert "App" in class_names

    def test_finds_dependencies(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        assert "requirements.txt" in result.dependencies

    def test_finds_entry_points(self, sample_project):
        scanner = CodebaseScanner(ScannerConfig())
        result = scanner.scan(sample_project)
        assert any("main.py" in ep for ep in result.entry_points)
