"""Shared data contracts for the processing engine."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DatasetMetadata:
    """Metadata describing an imported dataset."""

    filename: str
    file_format: str
    rows: int
    columns: int
    size_bytes: int
    sheet_name: str | None = None


@dataclass
class CleaningConfig:
    """Configuration for data cleaning operations."""

    strip_whitespace: bool = True

    normalize_column_names: bool = True

    remove_duplicates: bool = False

    missing_value_strategies: dict[str, str] = field(
        default_factory=dict
    )

    missing_value_fill_values: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class ValidationConfig:
    """Configuration for record validation."""

    required_columns: list[str] = field(
        default_factory=list
    )

    not_null_columns: list[str] = field(
        default_factory=list
    )

    data_types: dict[str, str] = field(
        default_factory=dict
    )

    email_columns: list[str] = field(
        default_factory=list
    )

    numeric_min: dict[str, float] = field(
        default_factory=dict
    )

    numeric_max: dict[str, float] = field(
        default_factory=dict
    )

    allowed_values: dict[str, list[Any]] = field(
        default_factory=dict
    )

    date_formats: dict[str, str] = field(
        default_factory=dict
    )


@dataclass
class TransformationConfig:
    """Configuration for data transformation."""

    dtype_conversions: dict[str, str] = field(
        default_factory=dict
    )

    category_mappings: dict[str, dict[str, str]] = field(
        default_factory=dict
    )

    date_formats: dict[str, str] = field(
        default_factory=dict
    )

    numeric_rounding: dict[str, int] = field(
        default_factory=dict
    )

    numeric_multipliers: dict[str, float] = field(
        default_factory=dict
    )

    rename_columns: dict[str, str] = field(
        default_factory=dict
    )

    drop_columns: list[str] = field(
        default_factory=list
    )


@dataclass
class ProcessingConfig:
    """Complete configuration for the processing pipeline."""

    cleaning: CleaningConfig = field(
        default_factory=CleaningConfig
    )

    validation: ValidationConfig = field(
        default_factory=ValidationConfig
    )

    transformation: TransformationConfig = field(
        default_factory=TransformationConfig
    )


@dataclass
class CleaningSummary:
    """Summary of cleaning operations."""

    rows_before: int = 0
    rows_after: int = 0

    columns_before: int = 0
    columns_after: int = 0

    missing_values_before: int = 0
    missing_values_after: int = 0

    duplicates_before: int = 0
    duplicates_removed: int = 0

    operations_applied: list[str] = field(
        default_factory=list
    )

    column_changes: dict[str, str] = field(
        default_factory=dict
    )

    warnings: list[str] = field(
        default_factory=list
    )


@dataclass
class TransformationSummary:
    """Summary of transformation operations."""

    operations_applied: list[str] = field(
        default_factory=list
    )

    columns_changed: list[str] = field(
        default_factory=list
    )

    rows_before: int = 0
    rows_after: int = 0

    columns_before: int = 0
    columns_after: int = 0

    warnings: list[str] = field(
        default_factory=list
    )


@dataclass
class ValidationResult:
    """Result of dataset validation."""

    valid_dataframe: Any

    invalid_dataframe: Any

    errors: list[dict[str, Any]] = field(
        default_factory=list
    )

    summary: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class ProcessingResult:
    """Complete result of a dataset processing workflow."""

    original_profile: dict[str, Any] = field(
        default_factory=dict
    )

    cleaning_summary: CleaningSummary | None = None

    initial_validation_result: ValidationResult | None = None

    transformation_summary: TransformationSummary | None = None

    final_validation_result: ValidationResult | None = None

    final_profile: dict[str, Any] = field(
        default_factory=dict
    )

    processed_dataframe: Any = None

    valid_dataframe: Any = None

    invalid_dataframe: Any = None

    quality_report: dict[str, Any] = field(
        default_factory=dict
    )

    processing_status: str = "pending"
