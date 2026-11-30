
"""Pure helpers for building validation configuration objects."""

import csv
import math
import numbers
from typing import Any

import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_integer_dtype,
    is_numeric_dtype,
)

from src.cleaning.cleaner import normalize_column_name
from src.core.models import CleaningConfig, ValidationConfig
from src.validation.validator import SUPPORTED_DATA_TYPES


def get_post_cleaning_column_mapping(
    dataframe: pd.DataFrame,
    cleaning_config: CleaningConfig | None = None,
) -> dict[str, pd.Series]:
    """Map post-cleaning column names to their original source Series."""

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if dataframe.columns.duplicated().any():
        raise ValueError(
            "Validation configuration is unavailable for duplicate source "
            "column labels. Enable column-name normalization in Data Cleaning "
            "or resolve duplicate labels in the source dataset."
        )

    config = cleaning_config or CleaningConfig()

    dropped_columns = {
        column
        for column, strategy in config.missing_value_strategies.items()
        if strategy == "drop_column"
    }

    source_columns = [
        column
        for column in dataframe.columns
        if column not in dropped_columns
    ]

    mapping: dict[str, pd.Series] = {}

    if config.normalize_column_names:
        used_names: set[str] = set()

        for index, original_column in enumerate(source_columns):
            base_name = normalize_column_name(
                original_column,
                index,
            )

            normalized_name = base_name
            suffix = 2

            while normalized_name in used_names:
                normalized_name = f"{base_name}_{suffix}"
                suffix += 1

            used_names.add(normalized_name)

            mapping[normalized_name] = dataframe[original_column]

    else:
        for original_column in source_columns:
            if not isinstance(original_column, str):
                raise ValueError(
                    "Column labels must be strings when column-name "
                    "normalization is disabled."
                )

            mapping[original_column] = dataframe[original_column]

    return mapping


def parse_column_list(value: str) -> list[str]:
    """Parse a comma-separated list of column names without duplicates."""

    if not value.strip():
        return []

    parsed = next(
        csv.reader(
            [value],
            skipinitialspace=True,
        )
    )

    columns = [
        item.strip()
        for item in parsed
        if item.strip()
    ]

    return list(dict.fromkeys(columns))


def _parse_numeric_value(
    value: str,
    field_name: str,
    column: str,
) -> float:
    """Parse a finite numeric constraint."""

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


def parse_allowed_values(
    value: str,
    series: pd.Series,
) -> list[Any]:
    """Parse comma-separated allowed values using the source column dtype."""

    if not value.strip():
        return []

    tokens = next(
        csv.reader(
            [value],
            skipinitialspace=True,
        )
    )

    tokens = [
        token.strip()
        for token in tokens
    ]

    if any(token == "" for token in tokens):
        raise ValueError(
            "Allowed values cannot contain empty entries."
        )

    parsed_values: list[Any] = []

    dtype = series.dtype
    non_missing = series.dropna()

    sample = (
        non_missing.iloc[0]
        if not non_missing.empty
        else None
    )

    is_boolean_column = (
        is_bool_dtype(dtype)
        or isinstance(sample, bool)
    )

    is_integer_column = (
        is_integer_dtype(dtype)
        or (
            isinstance(sample, numbers.Integral)
            and not isinstance(sample, bool)
        )
    )

    is_numeric_column = (
        is_numeric_dtype(dtype)
        or isinstance(sample, numbers.Real)
    )

    is_datetime_column = (
        is_datetime64_any_dtype(dtype)
        or isinstance(sample, pd.Timestamp)
    )

    for token in tokens:

        if is_boolean_column:
            normalized = token.lower()

            if normalized not in {
                "true",
                "false",
                "1",
                "0",
                "yes",
                "no",
            }:
                raise ValueError(
                    f"'{token}' is not a valid boolean allowed value."
                )

            parsed = normalized in {
                "true",
                "1",
                "yes",
            }

        elif is_integer_column:
            try:
                numeric = float(token)

            except ValueError as exc:
                raise ValueError(
                    f"'{token}' is not a valid integer allowed value."
                ) from exc

            if (
                not numeric.is_integer()
                or not math.isfinite(numeric)
            ):
                raise ValueError(
                    f"'{token}' is not a valid integer allowed value."
                )

            parsed = int(numeric)

        elif is_numeric_column:
            try:
                parsed = float(token)

            except ValueError as exc:
                raise ValueError(
                    f"'{token}' is not a valid numeric allowed value."
                ) from exc

            if not math.isfinite(parsed):
                raise ValueError(
                    "Allowed numeric values must be finite."
                )

            if is_integer_column:
                parsed = int(parsed)

        elif is_datetime_column:
            try:
                parsed = pd.to_datetime(
                    token,
                    errors="raise",
                )

            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"'{token}' is not a valid date/time allowed value."
                ) from exc

        else:
            parsed = token

        if parsed not in parsed_values:
            parsed_values.append(parsed)

    return parsed_values


def build_validation_config(
    dataframe: pd.DataFrame,
    cleaning_config: CleaningConfig | None = None,
    *,
    required_columns_text: str = "",
    not_null_columns: list[str] | None = None,
    data_types: dict[str, str] | None = None,
    email_columns: list[str] | None = None,
    numeric_min_inputs: dict[str, str] | None = None,
    numeric_max_inputs: dict[str, str] | None = None,
    allowed_value_inputs: dict[str, str] | None = None,
    date_format_inputs: dict[str, str] | None = None,
) -> ValidationConfig:
    """Build a ValidationConfig using post-cleaning column names."""

    column_mapping = get_post_cleaning_column_mapping(
        dataframe,
        cleaning_config,
    )

    available_columns = set(column_mapping)

    required = parse_column_list(
        required_columns_text
    )

    not_null = list(
        dict.fromkeys(not_null_columns or [])
    )

    types = dict(data_types or {})

    emails = list(
        dict.fromkeys(email_columns or [])
    )

    min_inputs = dict(numeric_min_inputs or {})
    max_inputs = dict(numeric_max_inputs or {})
    allowed_inputs = dict(allowed_value_inputs or {})
    date_inputs = dict(date_format_inputs or {})

    referenced_columns = (
        set(not_null)
        | set(types)
        | set(emails)
        | set(min_inputs)
        | set(max_inputs)
        | set(allowed_inputs)
        | set(date_inputs)
    )

    unknown_columns = referenced_columns - available_columns

    if unknown_columns:
        raise ValueError(
            "Validation rules reference unknown post-cleaning columns: "
            + ", ".join(sorted(unknown_columns))
        )

    invalid_types = {
        column: value
        for column, value in types.items()
        if value not in SUPPORTED_DATA_TYPES
    }

    if invalid_types:
        column, value = next(iter(invalid_types.items()))

        raise ValueError(
            f"Unsupported data type for '{column}': {value}."
        )

    numeric_min = {
        column: _parse_numeric_value(
            value,
            "Minimum",
            column,
        )
        for column, value in min_inputs.items()
        if value.strip()
    }

    numeric_max = {
        column: _parse_numeric_value(
            value,
            "Maximum",
            column,
        )
        for column, value in max_inputs.items()
        if value.strip()
    }

    for column in numeric_min.keys() & numeric_max.keys():
        if numeric_min[column] > numeric_max[column]:
            raise ValueError(
                f"Minimum value cannot exceed maximum value for '{column}'."
            )

    allowed_values = {
        column: parse_allowed_values(
            value,
            column_mapping[column],
        )
        for column, value in allowed_inputs.items()
        if value.strip()
    }

    date_formats = {
        column: value.strip()
        for column, value in date_inputs.items()
        if value.strip()
    }

    return ValidationConfig(
        required_columns=required,
        not_null_columns=not_null,
        data_types=types,
        email_columns=emails,
        numeric_min=numeric_min,
        numeric_max=numeric_max,
        allowed_values=allowed_values,
        date_formats=date_formats,
    )
