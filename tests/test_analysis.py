import io
import zipfile

from app.analysis import AnalysisInputError, analyse_file, analyse_upload, extract_metrics


def test_extracts_metrics_from_python_source():
    source = """
def calculate(value, enabled=False):
    if enabled and value > 0:
        return value * 2
    return 0
"""
    result = extract_metrics("sample.py", source)

    assert result["status"] == "ok"
    assert result["functions"] == 1
    assert result["parameters"] == 2
    assert result["cyclomatic_complexity"] >= 3
    assert result["return_statements"] == 2


def test_invalid_python_is_reported_without_a_score():
    result = analyse_file("broken.py", "def unfinished(:\n")

    assert result["status"] == "invalid_python"
    assert "Syntax error" in result["error"]
    assert "risk_score" not in result


def test_empty_source_is_valid_and_low_risk():
    result = analyse_file("empty.py", "")

    assert result["status"] == "ok"
    assert result["risk_score"] == 0
    assert result["risk_category"] == "LOW"


def test_risk_bands_and_recommendations_are_metric_driven():
    source = (
        "def f(x):\n"
        + "".join("    " * depth + "if x:\n" for depth in range(1, 6))
        + "                        return x\n"
    )
    result = analyse_file("nested.py", source)

    assert result["risk_category"] in {"LOW", "MEDIUM", "HIGH"}
    assert result["risk_score"] == min(result["risk_score"], 100)
    assert result["recommendations"]
    assert result["contributors"]


def test_zip_upload_analyses_only_python_files():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("src/app.py", "def hello():\n    return 'hi'\n")
        zipped.writestr("README.md", "not Python")

    results = analyse_upload("project.zip", archive.getvalue())

    assert len(results) == 1
    assert results[0]["filename"] == "src/app.py"
    assert results[0]["status"] == "ok"


def test_zip_path_traversal_is_rejected():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("../outside.py", "print('unsafe')")

    try:
        analyse_upload("project.zip", archive.getvalue())
    except AnalysisInputError as exc:
        assert "unsafe path" in str(exc)
    else:
        raise AssertionError("Unsafe ZIP path was accepted")


def test_invalid_encoding_is_reported():
    results = analyse_upload("bad.py", b"\xff\xfe")

    assert results[0]["status"] == "invalid_encoding"
    assert "UTF-8" in results[0]["error"]


def test_unsupported_upload_type_is_rejected():
    try:
        analyse_upload("program.js", b"")
    except AnalysisInputError as exc:
        assert ".py" in str(exc)
    else:
        raise AssertionError("Unsupported file was accepted")
