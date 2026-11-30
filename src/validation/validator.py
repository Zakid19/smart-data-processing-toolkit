"""Dataset structural and record validation."""

import math
import re
from typing import Any

import pandas as pd

from src.core.models import ValidationConfig, ValidationResult
from src.utils.exceptions import ValidationError
from src.utils.logger import logger


SUPPORTED_DATA_TYPES = {
    "string",
    "str",
    "integer",
    "int",
    "int64",
    "float",
    "float64",
    "numeric",
    "number",
    "boolean",
    "bool",
    "datetime",
    "date",
}

EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)


def _is_missing(value: Any) -> bool:
    """Determine whether a value is missing."""

    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _is_valid_data_type(
    value: Any,
    expected_type: str,
    date_format: str | None = None,
) -> bool:
    """Check whether a value matches an expected data type."""

    expected_type = expected_type.lower()

    if expected_type in {"string", "str"}:
        return isinstance(value, str)

    if expected_type in {"integer", "int", "int64"}:
        if isinstance(value, bool):
            return False

        try:
            numeric_value = float(value)

            return (
                math.isfinite(numeric_value)
                and numeric_value.is_integer()
            )
        except (TypeError, ValueError, OverflowError):
            return False

    if expected_type in {
        "float",
        "float64",
        "numeric",
        "number",
    }:
        if isinstance(value, bool):
            return False

        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError, OverflowError):
            return False

    if expected_type in {"boolean", "bool"}:
        if isinstance(value, bool):
            return True

        return (
            isinstance(value, str)
            and value.strip().lower() in {
                "true",
                "false",
                "yes",
                "no",
                "1",
                "0",
            }
        )

    if expected_type in {"datetime", "date"}:
        try:
            parsed = pd.to_datetime(
                value,
                format=date_format,
                errors="coerce",
            )

            return pd.notna(parsed)
        except (TypeError, ValueError):
            return False

    return False


def _validate_configuration(
    dataframe: pd.DataFrame,
    config: ValidationConfig,
) -> None:
    """Validate configuration before record validation."""

    missing_required = [
        column
        for column in config.required_columns
        if column not in dataframe.columns
    ]

    if missing_required:
        raise ValidationError(
            "Required columns are missing from the dataset.",
            details=", ".join(missing_required),
        )

    referenced_columns = (
        set(config.not_null_columns)
        | set(config.data_types)
        | set(config.email_columns)
        | set(config.numeric_min)
        | set(config.numeric_max)
        | set(config.allowed_values)
        | set(config.date_formats)
    )

    unknown_columns = referenced_columns - set(dataframe.columns)

    if unknown_columns:
        raise ValidationError(
            "Validation rules reference unknown columns.",
            details=", ".join(sorted(unknown_columns)),
        )

    for column, expected_type in config.data_types.items():
        if expected_type.lower() not in SUPPORTED_DATA_TYPES:
            raise ValidationError(
                f"Unsupported data type for column '{column}'.",
                details=expected_type,
            )

    for column, minimum in config.numeric_min.items():
        if not math.isfinite(minimum):
            raise ValidationError(
                f"Minimum value for '{column}' must be finite."
            )

    for column, maximum in config.numeric_max.items():
        if not math.isfinite(maximum):
            raise ValidationError(
                f"Maximum value for '{column}' must be finite."
            )

        if (
            column in config.numeric_min
            and config.numeric_min[column] > maximum
        ):
            raise ValidationError(
                f"Minimum value exceeds maximum for '{column}'."
            )


def validate_dataset(
    dataframe: pd.DataFrame,
    config: ValidationConfig | None = None,
) -> ValidationResult:
    """
    Validate dataset structure and individual records.

    Structural errors raise ValidationError.

    Record errors are returned as detailed validation issues.

    The input DataFrame is never modified.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise ValidationError(
            "Input must be a Pandas DataFrame."
        )

    config = config or ValidationConfig()

    try:
        _validate_configuration(
            dataframe,
            config,
        )

        issues: list[dict[str, Any]] = []

        invalid_positions: set[int] = set()

        def add_issue(
            row_position: int,
            row_index: Any,
            column: str,
            rule: str,
            message: str,
            value: Any,
        ) -> None:
            """Register a validation issue."""

            invalid_positions.add(row_position)

            issues.append(
                {
                    "row_position": row_position,
                    "row_index": row_index,
                    "column": column,
                    "rule": rule,
                    "message": message,
                    "value": (
                        str(value)
                        if not _is_missing(value)
                        else None
                    ),
                }
            )

        for row_position, (row_index, row) in enumerate(
            dataframe.iterrows()
        ):
            for column in config.not_null_columns:
                value = row[column]

                if _is_missing(value):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "not_null",
                        "Value must not be empty.",
                        value,
                    )

            for column, expected_type in config.data_types.items():
                value = row[column]

                if _is_missing(value):
                    continue

                date_format = config.date_formats.get(column)

                if not _is_valid_data_type(
                    value,
                    expected_type,
                    date_format,
                ):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "data_type",
                        f"Expected data type: {expected_type}.",
                        value,
                    )

            for column in config.email_columns:
                value = row[column]

                if _is_missing(value):
                    continue

                if (
                    not isinstance(value, str)
                    or not EMAIL_PATTERN.fullmatch(value.strip())
                ):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "email_format",
                        "Invalid email format.",
                        value,
                    )

            for column, minimum in config.numeric_min.items():
                value = row[column]

                if _is_missing(value):
                    continue

                try:
                    numeric_value = float(value)
                except (TypeError, ValueError, OverflowError):
                    continue

                if (
                    math.isfinite(numeric_value)
                    and numeric_value < minimum
                ):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "numeric_min",
                        f"Value must be greater than or equal to {minimum}.",
                        value,
                    )

            for column, maximum in config.numeric_max.items():
                value = row[column]

                if _is_missing(value):
                    continue

                try:
                    numeric_value = float(value)
                except (TypeError, ValueError, OverflowError):
                    continue

                if (
                    math.isfinite(numeric_value)
                    and numeric_value > maximum
                ):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "numeric_max",
                        f"Value must be less than or equal to {maximum}.",
                        value,
                    )

            for column, allowed_values in config.allowed_values.items():
                value = row[column]

                if _is_missing(value):
                    continue

                if value not in allowed_values:
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "allowed_values",
                        "Value is not included in allowed values.",
                        value,
                    )

            for column, date_format in config.date_formats.items():
                value = row[column]

                if _is_missing(value):
                    continue

                try:
                    parsed = pd.to_datetime(
                        value,
                        format=date_format,
                        errors="coerce",
                    )
                except (TypeError, ValueError):
                    parsed = pd.NaT

                if pd.isna(parsed):
                    add_issue(
                        row_position,
                        row_index,
                        column,
                        "date_format",
                        f"Expected date format: {date_format}.",
                        value,
                    )

        invalid_mask = [
            position in invalid_positions
            for position in range(len(dataframe))
        ]

        invalid_dataframe = dataframe.iloc[
            invalid_mask
        ].copy()

        valid_dataframe = dataframe.iloc[
            [not value for value in invalid_mask]
        ].copy()

        errors_by_rule: dict[str, int] = {}

        errors_by_column: dict[str, int] = {}

        for issue in issues:
            rule = issue["rule"]

            column = issue["column"]

            errors_by_rule[rule] = (
                errors_by_rule.get(rule, 0) + 1
            )

            errors_by_column[column] = (
                errors_by_column.get(column, 0) + 1
            )

        summary = {
            "total_records": len(dataframe),
            "valid_records": len(valid_dataframe),
            "invalid_records": len(invalid_dataframe),
            "total_errors": len(issues),
            "errors_by_rule": errors_by_rule,
            "errors_by_column": errors_by_column,
        }

        logger.info(
            "Validation completed: %s valid, %s invalid records.",
            summary["valid_records"],
            summary["invalid_records"],
        )

        return ValidationResult(
            valid_dataframe=valid_dataframe,
            invalid_dataframe=invalid_dataframe,
            errors=issues,
            summary=summary,
        )

    except ValidationError:
        raise

    except Exception as exc:
        logger.exception(
            "Dataset validation failed."
        )

        raise ValidationError(
            "Unable to validate the dataset.",
            details=str(exc),
        ) from exc
