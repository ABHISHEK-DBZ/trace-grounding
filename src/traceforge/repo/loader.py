from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from traceforge.utils.logging import get_logger
from traceforge.utils.paths import resolve_within
from traceforge.utils.subprocess import run_command

logger = get_logger(__name__)


class RepoSnapshot(BaseModel):
    """Pinned repository snapshot metadata."""

    repo_name: str
    repo_url: str
    local_path: Path
    commit_sha: str
    short_sha: str


def _normalize_repo_url(repo_spec: str) -> tuple[str, str]:
    """Return (repo_name, clone_url) from a GitHub slug or URL."""
    cleaned = repo_spec.strip().rstrip("/")
    if cleaned.startswith(("https://", "http://", "git@")):
        name = cleaned.split("/")[-1].removesuffix(".git")
        return name, cleaned
    if "/" in cleaned and not Path(cleaned).exists():
        name = cleaned.split("/")[-1].removesuffix(".git")
        return name, f"https://github.com/{cleaned}.git"
    path = Path(cleaned)
    return path.name, str(path.resolve())


def load_repository(
    repo_spec: str,
    target_repos_dir: Path,
    commit: Optional[str] = None,
) -> RepoSnapshot:
    """Load or clone a repository and pin it to an exact commit SHA."""
    candidate_path = Path(repo_spec)
    if candidate_path.exists() and (candidate_path / ".git").exists():
        repo_path = candidate_path.resolve()
        repo_name = repo_path.name
    else:
        repo_name, clone_url = _normalize_repo_url(repo_spec)
        repo_path = resolve_within(target_repos_dir, repo_name)
        if not (repo_path / ".git").exists():
            repo_path.parent.mkdir(parents=True, exist_ok=True)
            logger.info("Cloning %s into %s", clone_url, repo_path)
            run_command(["git", "clone", clone_url, str(repo_path)], check=True)

    if commit:
        logger.info("Checking out commit %s in %s", commit, repo_path)
        run_command(["git", "-C", str(repo_path), "checkout", commit], check=True)

    full_sha = run_command(
        ["git", "-C", str(repo_path), "rev-parse", "HEAD"], check=True
    ).stdout.strip()
    short_sha = run_command(
        ["git", "-C", str(repo_path), "rev-parse", "--short=7", "HEAD"], check=True
    ).stdout.strip()
    remote_res = run_command(
        ["git", "-C", str(repo_path), "remote", "get-url", "origin"], check=False
    )
    repo_url = remote_res.stdout.strip() if remote_res.ok else str(repo_path)

    return RepoSnapshot(
        repo_name=repo_name,
        repo_url=repo_url,
        local_path=repo_path,
        commit_sha=full_sha,
        short_sha=short_sha,
    )
