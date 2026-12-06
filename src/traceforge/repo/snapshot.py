from __future__ import annotations

from pathlib import Path

from traceforge.repo.loader import RepoSnapshot
from traceforge.utils.logging import get_logger
from traceforge.utils.subprocess import run_command

logger = get_logger(__name__)


def image_tag_for(snapshot: RepoSnapshot) -> str:
    """Return canonical Docker base image tag for a pinned snapshot."""
    safe_name = snapshot.repo_name.lower().replace("_", "-")
    return f"{safe_name}-base:{snapshot.short_sha}"


def ensure_base_image(
    snapshot: RepoSnapshot,
    project_root: Path,
    dockerfile: Path | None = None,
    force_rebuild: bool = False,
) -> str:
    """Build (if not cached) and verify the base Docker image for `snapshot`."""
    tag = image_tag_for(snapshot)
    df = (dockerfile or (project_root / "Dockerfile.base")).resolve()

    if not force_rebuild:
        inspect_res = run_command(["docker", "image", "inspect", tag], check=False)
        if inspect_res.ok:
            logger.info("Using cached base image %s", tag)
            return tag

    rel_repo = snapshot.local_path.resolve().relative_to(project_root.resolve())
    logger.info("Building base image %s from %s (REPO_PATH=%s)", tag, df, rel_repo)
    run_command(
        [
            "docker",
            "build",
            "-f",
            str(df),
            "--build-arg",
            f"REPO_PATH={rel_repo.as_posix()}",
            "-t",
            tag,
            str(project_root),
        ],
        timeout_sec=600,
        check=True,
    )

    verify_res = run_command(
        ["docker", "run", "--rm", "--network", "none", tag, "pytest", "--version"],
        timeout_sec=60,
        check=True,
    )
    logger.info("Verified base image %s: %s", tag, verify_res.stdout.strip())
    return tag
