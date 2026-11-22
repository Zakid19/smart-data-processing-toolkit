"""Centralized application settings."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final


@dataclass(frozen=True)
class Settings:
    """Application configuration."""

    app_name: str = "Smart Data Processing Toolkit"

    app_version: str = "0.1.0"

    app_description: str = (
        "A modular local-first application for "
        "dataset profiling, cleaning, validation, "
        "transformation, and export."
    )

    max_upload_size_mb: int = 100

    preview_rows: int = 10

    supported_extensions: tuple[str, ...] = (
        "csv",
        "xlsx",
    )

    log_level: str = "INFO"

    log_file_name: str = "app.log"

    log_max_bytes: int = 5 * 1024 * 1024

    log_backup_count: int = 3

    @property
    def project_root(self) -> Path:
        """Return the project root directory."""

        return Path(__file__).resolve().parent.parent

    @property
    def config_dir(self) -> Path:
        return self.project_root / "config"

    @property
    def source_dir(self) -> Path:
        return self.project_root / "src"

    @property
    def ui_dir(self) -> Path:
        return self.project_root / "ui"

    @property
    def tests_dir(self) -> Path:
        return self.project_root / "tests"

    @property
    def docs_dir(self) -> Path:
        return self.project_root / "docs"

    @property
    def sample_data_dir(self) -> Path:
        return self.project_root / "sample_data"

    @property
    def outputs_dir(self) -> Path:
        return self.project_root / "outputs"

    @property
    def logs_dir(self) -> Path:
        return self.project_root / "logs"

    @property
    def log_file_path(self) -> Path:
        return self.logs_dir / self.log_file_name

    def ensure_runtime_directories(self) -> None:
        """Create directories required at runtime."""

        directories = (
            self.sample_data_dir,
            self.outputs_dir,
            self.logs_dir,
        )

        for directory in directories:
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

    def get_max_upload_size_bytes(self) -> int:
        """Convert upload size from MB to bytes."""

        return self.max_upload_size_mb * 1024 * 1024


settings: Final[Settings] = Settings()
