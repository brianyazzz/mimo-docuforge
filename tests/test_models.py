"""Tests for data models."""
from src.models import Language, DocType, FunctionInfo, FileAnalysis, GeneratedDoc


def test_language_enum():
    assert Language.PYTHON.value == "python"
    assert Language.GO.value == "go"


def test_doc_type_enum():
    assert DocType.API_REFERENCE.value == "api_reference"
    assert DocType.ARCHITECTURE.value == "architecture"


def test_function_info():
    f = FunctionInfo(name="test", params=["a", "b"], return_type="str",
                     docstring="Test function", line_start=1, line_end=5)
    assert f.name == "test"
    assert len(f.params) == 2
    assert not f.is_async
