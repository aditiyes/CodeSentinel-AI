from __future__ import annotations

import ast
import io
import zipfile
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

from radon.metrics import mi_visit
from radon.raw import analyze as analyze_raw

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_SOURCE_BYTES = 1024 * 1024
MAX_ARCHIVE_FILES = 200
MAX_PYTHON_FILES = 100
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 20 * 1024 * 1024


class AnalysisInputError(ValueError):
    """Raised when an uploaded file is invalid or exceeds analysis limits."""


class _ComplexityVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.decisions = 0

    def visit_If(self, node: ast.If) -> None:
        self.decisions += 1
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.decisions += 1
        self.generic_visit(node)

    visit_AsyncFor = visit_For

    def visit_While(self, node: ast.While) -> None:
        self.decisions += 1
        self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.decisions += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        self.decisions += 1
        self.generic_visit(node)

    def visit_comprehension(self, node: ast.comprehension) -> None:
        self.decisions += 1 + len(node.ifs)
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        self.decisions += max(0, len(node.values) - 1)
        self.generic_visit(node)


class _NestingVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.depth = 0
        self.maximum = 0

    def _visit_nested(self, node: ast.AST) -> None:
        self.depth += 1
        self.maximum = max(self.maximum, self.depth)
        self.generic_visit(node)
        self.depth -= 1

    visit_If = _visit_nested
    visit_For = _visit_nested
    visit_AsyncFor = _visit_nested
    visit_While = _visit_nested
    visit_With = _visit_nested
    visit_AsyncWith = _visit_nested
    visit_Try = _visit_nested


def _function_nodes(tree: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def _function_length(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    end_line = max(
        (getattr(child, "end_lineno", node.lineno) or node.lineno)
        for child in ast.walk(node)
    )
    return max(1, end_line - node.lineno + 1)


def _argument_count(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    args = node.args
    return (
        len(args.posonlyargs)
        + len(args.args)
        + len(args.kwonlyargs)
        + int(args.vararg is not None)
        + int(args.kwarg is not None)
    )


def extract_metrics(filename: str, source: str) -> dict[str, Any]:
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return {
            "filename": filename,
            "status": "invalid_python",
            "error": f"Syntax error on line {exc.lineno or '?'}: {exc.msg}",
        }

    raw = analyze_raw(source)
    functions = _function_nodes(tree)
    module_complexity = _ComplexityVisitor()
    module_complexity.visit(tree)
    total_complexity = module_complexity.decisions + max(len(functions), 1)

    nesting = _NestingVisitor()
    nesting.visit(tree)

    parameters = sum(_argument_count(function) for function in functions)
    lengths = [_function_length(function) for function in functions]
    comment_density = raw.comments / max(raw.loc, 1)
    try:
        maintainability = round(float(mi_visit(source, multi=True)), 1)
    except (SyntaxError, ValueError, ZeroDivisionError):
        maintainability = 0.0

    code_lines = [
        line.strip()
        for line in source.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    duplicates = len(code_lines) - len(set(code_lines))
    broad_exceptions = sum(
        1
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler) and node.type is None
    )

    return {
        "filename": filename,
        "status": "ok",
        "loc": raw.loc,
        "logical_loc": raw.lloc,
        "functions": len(functions),
        "classes": sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)),
        "cyclomatic_complexity": total_complexity,
        "max_nesting_depth": nesting.maximum,
        "average_function_length": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "max_function_length": max(lengths, default=0),
        "parameters": parameters,
        "comment_density": round(comment_density, 3),
        "maintainability_index": maintainability,
        "imports": sum(
            isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree)
        ),
        "exception_handlers": sum(
            isinstance(node, ast.ExceptHandler) for node in ast.walk(tree)
        ),
        "broad_exception_handlers": broad_exceptions,
        "return_statements": sum(isinstance(node, ast.Return) for node in ast.walk(tree)),
        "duplicate_lines": duplicates,
    }


def _score(metrics: dict[str, Any]) -> tuple[int, str]:
    score = 0
    complexity = metrics["cyclomatic_complexity"]
    score += 20 if complexity > 15 else 10 if complexity > 8 else 0
    function_length = metrics["max_function_length"]
    score += 15 if function_length > 50 else 8 if function_length > 30 else 0
    nesting = metrics["max_nesting_depth"]
    score += 20 if nesting > 4 else 8 if nesting > 2 else 0
    maintainability = metrics["maintainability_index"]
    score += 20 if maintainability < 20 else 10 if maintainability < 40 else 0
    if metrics["loc"] > 400:
        score += 10
    if metrics["loc"] and metrics["comment_density"] < 0.05:
        score += 5
    score += min(metrics["broad_exception_handlers"] * 5, 10)
    score = min(score, 100)
    category = "HIGH" if score >= 70 else "MEDIUM" if score >= 40 else "LOW"
    return score, category


def _recommendations(metrics: dict[str, Any]) -> list[str]:
    recommendations = []
    if metrics["cyclomatic_complexity"] > 8:
        recommendations.append(
            "Reduce decision complexity by extracting branches into small, focused functions."
        )
    if metrics["max_function_length"] > 30:
        recommendations.append(
            "Break long functions into smaller, reusable components with clear responsibilities."
        )
    if metrics["max_nesting_depth"] > 2:
        recommendations.append(
            "Reduce deeply nested control flow using guard clauses or extracted helpers."
        )
    if metrics["maintainability_index"] < 40:
        recommendations.append(
            "Improve maintainability by simplifying the module and reviewing its structure."
        )
    if metrics["broad_exception_handlers"]:
        recommendations.append(
            "Review broad exception handlers and catch only errors the code can handle."
        )
    if metrics["duplicate_lines"]:
        recommendations.append(
            "Review repeated executable lines and consider extracting shared logic."
        )
    if not recommendations:
        recommendations.append(
            "No threshold-based warnings were found; review behavior with tests and code review."
        )
    return recommendations


def analyse_file(filename: str, source: str) -> dict[str, Any]:
    metrics = extract_metrics(filename, source)
    if metrics["status"] != "ok":
        return metrics
    score, category = _score(metrics)
    metrics["risk_score"] = score
    metrics["risk_category"] = category
    metrics["recommendations"] = _recommendations(metrics)
    metrics["contributors"] = [
        label
        for condition, label in (
            (metrics["cyclomatic_complexity"] > 8, "Elevated cyclomatic complexity"),
            (metrics["max_function_length"] > 30, "Long function"),
            (metrics["max_nesting_depth"] > 2, "Deeply nested control flow"),
            (metrics["maintainability_index"] < 40, "Low maintainability index"),
            (metrics["broad_exception_handlers"] > 0, "Broad exception handling"),
        )
        if condition
    ]
    return metrics


def _is_safe_member(name: str) -> bool:
    posix_path = PurePosixPath(name.replace("\\", "/"))
    windows_path = PureWindowsPath(name)
    return (
        not posix_path.is_absolute()
        and not windows_path.is_absolute()
        and not windows_path.drive
        and ".." not in posix_path.parts
        and ".." not in windows_path.parts
    )


def analyse_upload(filename: str, payload: bytes) -> list[dict[str, Any]]:
    if not filename or len(payload) > MAX_UPLOAD_BYTES:
        raise AnalysisInputError("Upload is empty or exceeds the 10 MB limit.")

    extension = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if extension == "py":
        if len(payload) > MAX_SOURCE_BYTES:
            raise AnalysisInputError("A Python source file may not exceed 1 MB.")
        files = [(PurePosixPath(filename.replace("\\", "/")).name, payload)]
    elif extension == "zip":
        try:
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                infos = archive.infolist()
                if len(infos) > MAX_ARCHIVE_FILES:
                    raise AnalysisInputError("The ZIP archive contains too many entries.")
                if sum(info.file_size for info in infos) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise AnalysisInputError("The ZIP archive expands beyond the 20 MB limit.")

                files = []
                for info in infos:
                    if not _is_safe_member(info.filename):
                        raise AnalysisInputError("The ZIP contains an unsafe path.")
                    if info.is_dir():
                        continue
                    mode = info.external_attr >> 16
                    if mode & 0o170000 == 0o120000:
                        raise AnalysisInputError("The ZIP contains a symbolic link.")
                    if not info.filename.lower().endswith(".py"):
                        continue
                    if info.file_size > MAX_SOURCE_BYTES:
                        raise AnalysisInputError("A Python source file in the ZIP exceeds 1 MB.")
                    if info.file_size and not info.compress_size:
                        raise AnalysisInputError("The ZIP contains an invalid compressed entry.")
                    if info.compress_size and info.file_size / info.compress_size > 1000:
                        raise AnalysisInputError("The ZIP contains a suspicious compression ratio.")
                    with archive.open(info) as entry:
                        content = bytearray()
                        while len(content) <= MAX_SOURCE_BYTES:
                            chunk = entry.read(min(64 * 1024, MAX_SOURCE_BYTES + 1 - len(content)))
                            if not chunk:
                                break
                            content.extend(chunk)
                        if len(content) > MAX_SOURCE_BYTES:
                            raise AnalysisInputError("A Python source file in the ZIP exceeds 1 MB.")
                    files.append((info.filename, bytes(content)))
                    if len(files) > MAX_PYTHON_FILES:
                        raise AnalysisInputError("The ZIP contains more than 100 Python files.")
        except (zipfile.BadZipFile, OSError) as exc:
            raise AnalysisInputError("The uploaded ZIP archive is invalid.") from exc
        except AnalysisInputError:
            raise
        except (RuntimeError, EOFError, ValueError, zipfile.LargeZipFile) as exc:
            raise AnalysisInputError("The uploaded ZIP archive is invalid.") from exc
        if not files:
            raise AnalysisInputError("The ZIP archive contains no Python files.")
    else:
        raise AnalysisInputError("Upload a .py file or a .zip project archive.")

    results = []
    for path, content in files:
        try:
            source = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            results.append(
                {
                    "filename": path,
                    "status": "invalid_encoding",
                    "error": "Source file is not valid UTF-8 text.",
                }
            )
            continue
        results.append(analyse_file(path, source))
    return results
