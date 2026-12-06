from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence

from traceforge.utils.logging import get_logger

logger = get_logger(__name__)


class SubprocessExecutionError(RuntimeError):
    """Raised when a required subprocess fails."""


@dataclass(frozen=True)
class CommandResult:
    """Structured result of a subprocess execution."""

    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


def run_command(
    args: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    timeout_sec: int = 300,
    env: Optional[Mapping[str, str]] = None,
    check: bool = False,
) -> CommandResult:
    """Execute a command using an explicit argument array (never shell=True)."""
    cmd = tuple(str(a) for a in args)
    merged_env = dict(os.environ)
    local_bin = str(Path.home() / ".local" / "bin")
    if local_bin not in merged_env.get("PATH", ""):
        merged_env["PATH"] = f"{local_bin}:{merged_env.get('PATH', '')}"
    if env:
        merged_env.update({k: str(v) for k, v in env.items()})

    logger.debug("Running command: %s (cwd=%s)", " ".join(cmd), cwd)
    try:
        proc = subprocess.run(
            list(cmd),
            cwd=str(cwd) if cwd else None,
            env=merged_env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            shell=False,
        )
        result = CommandResult(
            command=cmd,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            timed_out=False,
        )
    except subprocess.TimeoutExpired as exc:
        result = CommandResult(
            command=cmd,
            returncode=-1,
            stdout=exc.stdout.decode("utf-8", errors="replace")
            if isinstance(exc.stdout, bytes)
            else (exc.stdout or ""),
            stderr=exc.stderr.decode("utf-8", errors="replace")
            if isinstance(exc.stderr, bytes)
            else (exc.stderr or f"Timed out after {timeout_sec}s"),
            timed_out=True,
        )

    if check and not result.ok:
        raise SubprocessExecutionError(
            f"Command failed (rc={result.returncode}, timed_out={result.timed_out}): "
            f"{' '.join(cmd)}\nSTDERR:\n{result.stderr[-1000:]}"
        )
    return result
