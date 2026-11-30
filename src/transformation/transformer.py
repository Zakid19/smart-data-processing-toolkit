"""Dataset transformation operations."""

import math
from typing import Any

import pandas as pd
from pandas.api.types import is_numeric_dtype

from src.core.models import (
    TransformationConfig,
    TransformationSummary,
)
from src.utils.exceptions import TransformationError
from src.utils.logger import logger


SUPPORTED_DTYPES = {
    "string", "str",
    "int", "int64", "Int64",
    "float", "float64", "numeric",
    "bool", "boolean",
    "datetime", "date",
    "category",
}


def _is_missing(value: Any) -> bool:
    """Check whether a scalar value is missing."""

    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _convert_boolean(value: Any) -> Any:
    """Convert supported boolean representations."""

    if _is_missing(value):
        return pd.NA

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)

    if isinstance(value, str):
        normalized = value.strip().lower()

        if normalized in {"true", "yes", "1"}:
            return True

        if normalized in {"false", "no", "0"}:
            return False

    raise ValueError(
        f"Unsupported boolean value: {value}"
    )


def _convert_column(
    series: pd.Series,
    target_type: str,
    date_format: str | None = None,
) -> tuple[pd.Series, list[str]]:
    """Convert a column while preserving unconvertible values."""

    if target_type not in SUPPORTED_DTYPES:
        raise TransformationError(
            f"Unsupported target data type: {target_type}"
        )

    normalized_type = target_type.lower()

    warnings = []

    if normalized_type in {"string", "str"}:
        return series.astype("string"), warnings

    if normalized_type in {"int", "int64", "Int64"}:
        converted_values = []
        invalid_count = 0

        for value in series.tolist():
            if _is_missing(value):
                converted_values.append(value)
                continue

            try:
                numeric_value = float(value)

                if (
                    not math.isfinite(numeric_value)
                    or not numeric_value.is_integer()
                ):
                    raise ValueError("Invalid integer value.")

                converted_values.append(int(numeric_value))

            except (TypeError, ValueError, OverflowError):
                converted_values.append(value)
                invalid_count += 1

        has_missing = any(
            _is_missing(value)
            for value in converted_values
        )

        if invalid_count:
            warnings.append(
                f"Column '{series.name}': "
                f"{invalid_count} values could not be converted to integer."
            )

            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="object",
            )

        elif target_type == "Int64":
            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
            ).astype("Int64")

        elif has_missing:
            warnings.append(
                f"Column '{series.name}': missing values were preserved. "
                "Use Int64 for nullable integer conversion."
            )

            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="object",
            )

        else:
            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="int64",
            )

        return result, warnings

    if normalized_type in {"float", "float64", "numeric"}:
        converted_values = []
        invalid_count = 0

        for value in series.tolist():
            if _is_missing(value):
                converted_values.append(value)
                continue

            try:
                numeric_value = float(value)

                if not math.isfinite(numeric_value):
                    raise ValueError("Non-finite numeric value.")

                converted_values.append(numeric_value)

            except (TypeError, ValueError, OverflowError):
                converted_values.append(value)
                invalid_count += 1

        if invalid_count:
            warnings.append(
                f"Column '{series.name}': "
                f"{invalid_count} values could not be converted to numeric."
            )

            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="object",
            )
        else:
            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="float64",
            )

        return result, warnings

    if normalized_type in {"bool", "boolean"}:
        converted_values = []
        invalid_count = 0

        for value in series.tolist():
            try:
                converted_values.append(
                    _convert_boolean(value)
                )
            except ValueError:
                converted_values.append(value)
                invalid_count += 1

        if invalid_count:
            warnings.append(
                f"Column '{series.name}': "
                f"{invalid_count} values could not be converted to boolean."
            )

            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="object",
            )
        else:
            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="boolean",
            )

        return result, warnings

    if normalized_type in {"datetime", "date"}:
        if (
            date_format is None
            and not pd.api.types.is_datetime64_any_dtype(series)
        ):
            raise TransformationError(
                "Explicit date format is required for "
                "string-to-datetime conversion."
            )

        if pd.api.types.is_datetime64_any_dtype(series):
            return pd.to_datetime(
                series,
                errors="raise",
            ), warnings

        converted_values = []
        invalid_count = 0

        for value in series.tolist():
            if _is_missing(value):
                converted_values.append(pd.NaT)
                continue

            try:
                converted_values.append(
                    pd.to_datetime(
                        value,
                        format=date_format,
                        errors="raise",
                    )
                )
            except (TypeError, ValueError):
                converted_values.append(value)
                invalid_count += 1

        if invalid_count:
            warnings.append(
                f"Column '{series.name}': "
                f"{invalid_count} values could not be converted to datetime."
            )

            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
                dtype="object",
            )
        else:
            result = pd.Series(
                converted_values,
                index=series.index,
                name=series.name,
            )

        return result, warnings

    if normalized_type == "category":
        return series.astype("category"), warnings

    raise TransformationError(
        f"Unsupported target data type: {target_type}"
    )


def transform_dataset(
    dataframe: pd.DataFrame,
    config: TransformationConfig | None = None,
) -> tuple[pd.DataFrame, TransformationSummary]:
    """Transform a dataset using explicit configuration."""

    if not isinstance(dataframe, pd.DataFrame):
        raise TransformationError(
            "Input must be a Pandas DataFrame."
        )

    config = config or TransformationConfig()

    result = dataframe.copy(deep=True)

    summary = TransformationSummary(
        rows_before=len(result),
        rows_after=len(result),
        columns_before=len(result.columns),
        columns_after=len(result.columns),
    )

    try:
        referenced_columns = (
            set(config.dtype_conversions)
            | set(config.category_mappings)
            | set(config.date_formats)
            | set(config.numeric_rounding)
            | set(config.numeric_multipliers)
            | set(config.rename_columns)
            | set(config.drop_columns)
        )

        unknown_columns = referenced_columns - set(result.columns)

        if unknown_columns:
            raise TransformationError(
                "Transformation references unknown columns.",
                details=", ".join(sorted(unknown_columns)),
            )

        for column, target_type in config.dtype_conversions.items():
            result[column], warnings = _convert_column(
                result[column],
                target_type,
                config.date_formats.get(column),
            )

            summary.warnings.extend(warnings)

            summary.operations_applied.append(
                f"dtype_conversion:{column}:{target_type}"
            )

            summary.columns_changed.append(column)

        for column, mappings in config.category_mappings.items():
            result[column] = result[column].replace(mappings)

            summary.operations_applied.append(
                f"category_standardization:{column}"
            )

            summary.columns_changed.append(column)

        for column, multiplier in config.numeric_multipliers.items():
            if not is_numeric_dtype(result[column]):
                raise TransformationError(
                    f"Numeric multiplier requires a numeric column: {column}"
                )

            result[column] = result[column] * multiplier

            summary.operations_applied.append(
                f"numeric_multiplier:{column}"
            )

            summary.columns_changed.append(column)

        for column, decimals in config.numeric_rounding.items():
            if decimals < 0:
                raise TransformationError(
                    f"Rounding precision cannot be negative: {column}"
                )

            if not is_numeric_dtype(result[column]):
                raise TransformationError(
                    f"Numeric rounding requires a numeric column: {column}"
                )

            result[column] = result[column].round(decimals)

            summary.operations_applied.append(
                f"numeric_rounding:{column}"
            )

            summary.columns_changed.append(column)

        if config.rename_columns:
            final_columns = [
                config.rename_columns.get(column, column)
                for column in result.columns
            ]

            if len(final_columns) != len(set(final_columns)):
                raise TransformationError(
                    "Column renaming would create duplicate column names."
                )

            result = result.rename(
                columns=config.rename_columns
            )

            summary.operations_applied.append(
                "rename_columns"
            )

        if config.drop_columns:
            result = result.drop(
                columns=config.drop_columns
            )

            summary.operations_applied.append(
                "drop_columns"
            )

        summary.columns_changed = list(
            dict.fromkeys(summary.columns_changed)
        )

        summary.rows_after = len(result)

        summary.columns_after = len(result.columns)

        logger.info(
            "Transformation completed: %s operations applied.",
            len(summary.operations_applied),
        )

        return result, summary

    except TransformationError:
        raise

    except Exception as exc:
        logger.exception(
            "Data transformation failed."
        )

        raise TransformationError(
            "Unable to transform the dataset.",
            details=str(exc),
        ) from exc
