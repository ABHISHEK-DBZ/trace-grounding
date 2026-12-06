from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


class Settings(BaseModel):
    """Runtime configuration for TraceForge."""

    project_root: Path = Field(default=PROJECT_ROOT)
    target_repos_dir: Path = Field(default=PROJECT_ROOT / "target_repos")
    generated_tasks_dir: Path = Field(default=PROJECT_ROOT / "generated_tasks")
    artifacts_dir: Path = Field(default=PROJECT_ROOT / "artifacts")
    reports_dir: Path = Field(default=PROJECT_ROOT / "reports")
    logs_dir: Path = Field(default=PROJECT_ROOT / "logs")

    gemini_api_key: Optional[str] = Field(
        default_factory=lambda: os.environ.get("GEMINI_API_KEY") or None
    )
    gemini_model: str = Field(
        default_factory=lambda: os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
    )

    prompt_version: str = "v1.0.0"
    schema_version: str = "v1.0.0"
    default_seed: int = 42
    harbor_bin: str = Field(
        default_factory=lambda: os.environ.get("HARBOR_BIN")
        or (
            str(Path.home() / ".venvs" / "harbor025" / "bin" / "harbor")
            if (Path.home() / ".venvs" / "harbor025" / "bin" / "harbor").exists()
            else "harbor"
        )
    )

    docker_timeout_sec: int = 300
    harbor_timeout_sec: int = 300
    mutation_kill_threshold: float = 0.80
    frontier_min_solve_rate: float = 0.0
    frontier_max_solve_rate: float = 0.70

    def ensure_dirs(self) -> None:
        for d in (
            self.target_repos_dir,
            self.generated_tasks_dir,
            self.artifacts_dir,
            self.reports_dir,
            self.logs_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)
