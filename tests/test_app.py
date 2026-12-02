import io
import zipfile

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_loads():
    response = client.get("/")

    assert response.status_code == 200
    assert "Find risky code" in response.text


def test_health_endpoint():
    assert client.get("/healthz").json() == {"status": "ok"}


def test_analyze_upload_returns_results():
    response = client.post(
        "/analyze",
        files={"file": ("sample.py", b"def add(a, b):\n    return a + b\n", "text/x-python")},
    )

    assert response.status_code == 200
    assert "sample.py" in response.text
    assert "Demonstration mode" in response.text


def test_bad_archive_is_rejected_with_actionable_message():
    response = client.post(
        "/analyze",
        files={"file": ("broken.zip", b"not a zip file", "application/zip")},
    )

    assert response.status_code == 400
    assert "invalid" in response.text.lower()


def test_csv_export_returns_analysis_rows():
    response = client.post(
        "/export.csv",
        files={"file": ("sample.py", b"x = 1\n", "text/x-python")},
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "maintainability_index" in response.text
    assert "sample.py" in response.text


def test_zip_upload_returns_all_python_files():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("one.py", "value = 1\n")
        zipped.writestr("two.py", "value = 2\n")
    response = client.post(
        "/analyze",
        files={"file": ("project.zip", archive.getvalue(), "application/zip")},
    )

    assert response.status_code == 200
    assert "one.py" in response.text
    assert "two.py" in response.text
