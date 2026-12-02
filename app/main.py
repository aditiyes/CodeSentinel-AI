from __future__ import annotations

import csv
import io
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app.analysis import AnalysisInputError, MAX_UPLOAD_BYTES, analyse_upload

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(
    title="CodeSentinel AI",
    description="Transparent Python code metrics and heuristic risk assessment.",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html")


@app.get("/healthz")
async def health() -> dict[str, str]:
    return {"status": "ok"}


async def _read_limited(upload: UploadFile) -> bytes:
    contents = bytearray()
    while True:
        chunk = await upload.read(64 * 1024)
        if not chunk:
            break
        contents.extend(chunk)
        if len(contents) > MAX_UPLOAD_BYTES:
            raise AnalysisInputError("Upload exceeds the 10 MB limit.")
    return bytes(contents)


async def _analyse(upload: UploadFile) -> list[dict]:
    try:
        return analyse_upload(upload.filename or "", await _read_limited(upload))
    except AnalysisInputError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await upload.close()


@app.post("/analyze", response_class=HTMLResponse)
async def analyze(request: Request, file: UploadFile = File(...)) -> HTMLResponse:
    try:
        results = await _analyse(file)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {"error": str(exc.detail)},
            status_code=exc.status_code,
        )

    valid_results = [row for row in results if row["status"] == "ok"]
    summary = {
        "files": len(results),
        "analyzed": len(valid_results),
        "high": sum(row["risk_category"] == "HIGH" for row in valid_results),
        "medium": sum(row["risk_category"] == "MEDIUM" for row in valid_results),
        "low": sum(row["risk_category"] == "LOW" for row in valid_results),
        "average_maintainability": round(
            sum(row["maintainability_index"] for row in valid_results) / len(valid_results), 1
        )
        if valid_results
        else None,
    }
    return templates.TemplateResponse(
        request, "results.html", {"results": results, "summary": summary}
    )


@app.post("/export.csv")
async def export_csv(file: UploadFile = File(...)) -> StreamingResponse:
    results = await _analyse(file)
    output = io.StringIO()
    columns = [
        "filename",
        "status",
        "risk_score",
        "risk_category",
        "loc",
        "logical_loc",
        "functions",
        "classes",
        "cyclomatic_complexity",
        "max_nesting_depth",
        "average_function_length",
        "max_function_length",
        "parameters",
        "comment_density",
        "maintainability_index",
        "imports",
        "exception_handlers",
        "return_statements",
        "duplicate_lines",
        "error",
    ]
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(results)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="codesentinel-analysis.csv"'},
    )
