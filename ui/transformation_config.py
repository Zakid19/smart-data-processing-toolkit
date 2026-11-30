
"""Pure helpers for building transformation configuration objects."""

import math
from datetime import datetime

import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from src.core.models import CleaningConfig, TransformationConfig
from src.transformation.transformer import SUPPORTED_DTYPES
from ui.validation_config import get_post_cleaning_column_mapping


NUMERIC_TARGET_TYPES = {
    "int",
    "int64",
    "Int64",
    "float",
    "float64",
    "numeric",
}

DATETIME_TARGET_TYPES = {"datetime", "date"}


def parse_category_mapping_text(value: str) -> dict[str, str]:
    """Parse one category mapping per line using the source => target format."""

    mappings: dict[str, str] = {}

    for line_number, raw_line in enumerate(value.splitlines(), start=1):
        line = raw_line.strip()

        if not line:
            continue

        if "=>" not in line:
            raise ValueError(
                f"Category mapping line {line_number} must use 'source => target'."
            )

        source, target = line.split("=>", 1)
        source = source.strip()
        target = target.strip()

        if not source or not target:
            raise ValueError(
                f"Category mapping line {line_number} must contain both source and target values."
            )

        if source in mappings:
            raise ValueError(
                f"Duplicate category mapping source '{source}'."
            )

        mappings[source] = target

    return mappings


def _parse_finite_float(value: str, field_name: str, column: str) -> float:
    """Parse a finite numeric value."""

    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{field_name} for '{column}' must be a valid number."
        ) from exc

    if not math.isfinite(parsed):
        raise ValueError(
            f"{field_name} for '{column}' must be finite."
        )

    return parsed


def _validate_date_format(value: str, column: str) -> str:
    """Check that a date format is non-empty and usable."""

    normalized = value.strip()

    if not normalized:
        raise ValueError(
            f"An explicit date format is required for '{column}'."
        )

    try:
        datetime.now().strftime(normalized)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Date format for '{column}' is invalid."
        ) from exc

    return normalized


def build_transformation_config(
    dataframe: pd.DataFrame,
    cleaning_config: CleaningConfig | None = None,
    *,
    dtype_conversions: dict[str, str] | None = None,
    category_mapping_inputs: dict[str, str] | None = None,
    date_format_inputs: dict[str, str] | None = None,
    numeric_rounding_inputs: dict[str, str] | None = None,
    numeric_multiplier_inputs: dict[str, str] | None = None,
    rename_inputs: dict[str, str] | None = None,
    drop_columns: list[str] | None = None,
) -> TransformationConfig:
    """Build and validate TransformationConfig using post-cleaning columns."""

    column_mapping = get_post_cleaning_column_mapping(
        dataframe,
        cleaning_config,
    )

    available_columns = set(column_mapping)

    conversions = dict(dtype_conversions or {})
    mapping_inputs = dict(category_mapping_inputs or {})
    date_inputs = dict(date_format_inputs or {})
    rounding_inputs = dict(numeric_rounding_inputs or {})
    multiplier_inputs = dict(numeric_multiplier_inputs or {})
    rename_inputs = dict(rename_inputs or {})

    drops = list(dict.fromkeys(drop_columns or []))

    referenced_columns = (
        set(conversions)
        | set(mapping_inputs)
        | set(date_inputs)
        | set(rounding_inputs)
        | set(multiplier_inputs)
        | set(rename_inputs)
        | set(drops)
    )

    unknown_columns = referenced_columns - available_columns

    if unknown_columns:
        raise ValueError(
            "Transformation rules reference unknown post-cleaning columns: "
            + ", ".join(sorted(unknown_columns))
        )

    for column, target_type in conversions.items():
        if target_type not in SUPPORTED_DTYPES:
            raise ValueError(
                f"Unsupported target data type for '{column}': {target_type}."
            )

    category_mappings = {
        column: parse_category_mapping_text(value)
        for column, value in mapping_inputs.items()
        if value.strip()
    }

    for column in category_mappings:
        target_type = conversions.get(column)

        if (
            target_type == "category"
            or str(column_mapping[column].dtype) == "category"
        ):
            raise ValueError(
                f"Category mapping for '{column}' cannot be combined with category dtype. "
                "Choose a string-compatible dtype before applying category mappings."
            )

    date_formats: dict[str, str] = {}

    for column, value in date_inputs.items():
        if not value.strip():
            continue

        if conversions.get(column) not in DATETIME_TARGET_TYPES:
            raise ValueError(
                f"Date format for '{column}' requires a datetime/date dtype conversion."
            )

        date_formats[column] = _validate_date_format(
            value,
            column,
        )

    for column, target_type in conversions.items():
        if target_type in DATETIME_TARGET_TYPES:
            if (
                not is_datetime64_any_dtype(column_mapping[column].dtype)
                and column not in date_formats
            ):
                raise ValueError(
                    f"An explicit date format is required for '{column}' when converting text to datetime."
                )

    numeric_rounding: dict[str, int] = {}

    for column, value in rounding_inputs.items():
        if not value.strip():
            continue

        try:
            decimals = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Rounding precision for '{column}' must be a whole number."
            ) from exc

        if decimals < 0:
            raise ValueError(
                f"Rounding precision for '{column}' cannot be negative."
            )

        numeric_rounding[column] = decimals

    numeric_multipliers: dict[str, float] = {}

    for column, value in multiplier_inputs.items():
        if not value.strip():
            continue

        multiplier = _parse_finite_float(
            value,
            "Numeric multiplier",
            column,
        )

        source_is_numeric = is_numeric_dtype(
            column_mapping[column].dtype
        )

        converted_is_numeric = (
            conversions.get(column) in NUMERIC_TARGET_TYPES
        )

        if not source_is_numeric and not converted_is_numeric:
            raise ValueError(
                f"Numeric multiplier for '{column}' requires a numeric source column "
                "or a numeric dtype conversion."
            )

        numeric_multipliers[column] = multiplier

    for column in numeric_rounding:
        source_is_numeric = is_numeric_dtype(
            column_mapping[column].dtype
        )

        converted_is_numeric = (
            conversions.get(column) in NUMERIC_TARGET_TYPES
        )

        if not source_is_numeric and not converted_is_numeric:
            raise ValueError(
                f"Numeric rounding for '{column}' requires a numeric source column "
                "or a numeric dtype conversion."
            )

    rename_columns: dict[str, str] = {}

    for column, target in rename_inputs.items():
        normalized_target = target.strip()

        if not normalized_target:
            raise ValueError(
                f"New column name for '{column}' cannot be empty."
            )

        if normalized_target != column:
            rename_columns[column] = normalized_target

    overlap = set(rename_columns) & set(drops)

    if overlap:
        raise ValueError(
            "A column cannot be renamed and dropped in the same transformation: "
            + ", ".join(sorted(overlap))
        )

    final_names = [
        rename_columns.get(column, column)
        for column in column_mapping
    ]

    if len(final_names) != len(set(final_names)):
        raise ValueError(
            "Column renaming would create duplicate column names."
        )

    return TransformationConfig(
        dtype_conversions=conversions,
        category_mappings=category_mappings,
        date_formats=date_formats,
        numeric_rounding=numeric_rounding,
        numeric_multipliers=numeric_multipliers,
        rename_columns=rename_columns,
        drop_columns=drops,
    )
