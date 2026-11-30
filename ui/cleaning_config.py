"""Pure helpers for building and reviewing cleaning configurations."""

from typing import Any

import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_integer_dtype,
    is_numeric_dtype,
)

from src.cleaning.cleaner import SUPPORTED_MISSING_STRATEGIES
from src.core.models import CleaningConfig


def coerce_constant_value(value: str, series: pd.Series) -> Any:
    """Convert a constant fill value to a value compatible with a column."""

    dtype = series.dtype
    text_value = str(value)

    if is_bool_dtype(dtype):
        normalized = text_value.strip().lower()
        if normalized not in {"true", "false"}:
            raise ValueError("Boolean columns accept only 'true' or 'false'.")
        return normalized == "true"

    if is_integer_dtype(dtype):
        try:
            numeric_value = float(text_value)
        except ValueError as exc:
            raise ValueError("Enter a valid whole number for this column.") from exc
        if not numeric_value.is_integer():
            raise ValueError("Integer columns require a whole-number fill value.")
        return int(numeric_value)

    if is_numeric_dtype(dtype):
        try:
            return float(text_value)
        except ValueError as exc:
            raise ValueError("Enter a valid numeric fill value for this column.") from exc

    if is_datetime64_any_dtype(dtype):
        try:
            return pd.to_datetime(text_value, errors="raise")
        except (TypeError, ValueError) as exc:
            raise ValueError("Enter a valid date/time fill value for this column.") from exc

    if isinstance(dtype, pd.CategoricalDtype):
        for category in series.cat.categories:
            if str(category) == text_value:
                return category
        raise ValueError(
            "For categorical columns, the constant must match an existing category."
        )

    return text_value


def build_cleaning_config(
    dataframe: pd.DataFrame,
    *,
    strip_whitespace: bool = True,
    normalize_column_names: bool = True,
    remove_duplicates: bool = False,
    missing_value_strategies: dict[Any, str] | None = None,
    constant_fill_inputs: dict[Any, str] | None = None,
) -> CleaningConfig:
    """Build a validated CleaningConfig using original source column names."""

    strategies = dict(missing_value_strategies or {})
    constant_inputs = dict(constant_fill_inputs or {})

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if dataframe.columns.duplicated().any() and strategies:
        raise ValueError(
            "Missing-value strategies cannot target duplicate column names. "
            "Normalize the column names first or remove duplicate labels."
        )

    fill_values: dict[Any, Any] = {}

    for column, strategy in strategies.items():
        if column not in dataframe.columns:
            raise ValueError(f"Unknown column in cleaning configuration: {column}")

        if strategy not in SUPPORTED_MISSING_STRATEGIES:
            raise ValueError(f"Unsupported missing-value strategy: {strategy}")

        if strategy in {"mean", "median"} and not is_numeric_dtype(dataframe[column]):
            raise ValueError(
                f"Strategy '{strategy}' requires a numeric column: {column}"
            )

        if strategy == "constant":
            if column not in constant_inputs:
                raise ValueError(
                    f"A constant fill value is required for column: {column}"
                )
            fill_values[column] = coerce_constant_value(
                constant_inputs[column],
                dataframe[column],
            )

    return CleaningConfig(
        strip_whitespace=strip_whitespace,
        normalize_column_names=normalize_column_names,
        remove_duplicates=remove_duplicates,
        missing_value_strategies=strategies,
        missing_value_fill_values=fill_values,
    )


def estimate_cleaning_impact(
    dataframe: pd.DataFrame,
    config: CleaningConfig,
) -> dict[str, int]:
    """Estimate row/column removals from the selected cleaning options."""

    row_drop_columns = [
        column
        for column, strategy in config.missing_value_strategies.items()
        if strategy == "drop_rows"
    ]
    column_drop_count = sum(
        strategy == "drop_column"
        for strategy in config.missing_value_strategies.values()
    )

    estimated_rows_removed = 0
    if row_drop_columns:
        estimated_rows_removed = int(
            dataframe[row_drop_columns].isna().any(axis=1).sum()
        )

    try:
        estimated_duplicates = int(dataframe.duplicated().sum())
    except (TypeError, ValueError):
        estimated_duplicates = 0

    return {
        "rows_removed_by_missing_values": estimated_rows_removed,
        "columns_removed_by_missing_values": int(column_drop_count),
        "duplicate_rows_before_cleaning": estimated_duplicates,
    }
