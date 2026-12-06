from __future__ import annotations

import logging
from pathlib import Path

import pytest

from traceforge.repo.baseline import extract_failing_nodeids, parse_pytest_summary
from traceforge.utils.logging import SecretRedactingFilter
from traceforge.utils.paths import PathTraversalError, normalize_lf, resolve_within
from traceforge.utils.subprocess import run_command


def test_resolve_within_allows_safe_subpath(tmp_path: Path) -> None:
    target = resolve_within(tmp_path, "sub/file.txt")
    assert target == (tmp_path / "sub" / "file.txt").resolve()


def test_resolve_within_blocks_traversal(tmp_path: Path) -> None:
    with pytest.raises(PathTraversalError):
        resolve_within(tmp_path, "../../etc/passwd")


def test_normalize_lf() -> None:
    assert normalize_lf("a\r\nb\rc\n") == "a\nb\nc\n"


def test_secret_redacting_filter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSySecretTestKey1234567890")
    flt = SecretRedactingFilter()
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg="Using key AIzaSySecretTestKey1234567890 in request",
        args=(),
        exc_info=None,
    )
    flt.filter(record)
    assert "AIzaSySecretTestKey1234567890" not in record.msg
    assert "[REDACTED:GEMINI_API_KEY]" in record.msg


def test_run_command_array() -> None:
    res = run_command(["python3", "-c", "print('hello')"])
    assert res.ok
    assert res.stdout.strip() == "hello"


def test_parse_pytest_summary() -> None:
    sample = "2615 passed, 13 skipped, 2 xfailed in 12.34s"
    parsed = parse_pytest_summary(sample)
    assert parsed["passed"] == 2615
    assert parsed["skipped"] == 13
    assert parsed["xfailed"] == 2
    assert parsed["failed"] == 0
    assert parsed["duration_sec"] == 12.34


def test_extract_failing_nodeids() -> None:
    sample = "FAILED tests/test_a.py::test_one\nERROR tests/test_b.py::test_two\n"
    assert extract_failing_nodeids(sample) == [
        "tests/test_a.py::test_one",
        "tests/test_b.py::test_two",
    ]
