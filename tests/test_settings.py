"""Tests for application settings."""

from pathlib import Path

from config.settings import settings


def test_application_name() -> None:
    """Application name must be configured."""

    assert settings.app_name == "Smart Data Processing Toolkit"


def test_application_version() -> None:
    """Application version must be configured."""

    assert settings.app_version == "0.1.0"


def test_project_root_exists() -> None:
    """Project root must exist."""

    assert settings.project_root.exists()

    assert settings.project_root.is_dir()


def test_project_root_is_path() -> None:
    """Project root must return a Path object."""

    assert isinstance(settings.project_root, Path)


def test_supported_extensions() -> None:
    """Supported extensions must include CSV and XLSX."""

    assert "csv" in settings.supported_extensions

    assert "xlsx" in settings.supported_extensions


def test_upload_size_configuration() -> None:
    """Upload size must be a positive value."""

    assert settings.max_upload_size_mb > 0


def test_preview_rows_configuration() -> None:
    """Preview row limit must be positive."""

    assert settings.preview_rows > 0


def test_upload_size_conversion() -> None:
    """Upload size must be converted correctly to bytes."""

    expected_size = settings.max_upload_size_mb * 1024 * 1024

    assert settings.get_max_upload_size_bytes() == expected_size
