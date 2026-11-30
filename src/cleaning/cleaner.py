"""Dataset cleaning operations."""

import re
from typing import Any

import pandas as pd
from pandas.api.types import is_numeric_dtype

from src.core.models import CleaningConfig, CleaningSummary
from src.utils.exceptions import CleaningError
from src.utils.logger import logger


SUPPORTED_MISSING_STRATEGIES = {
    "leave",
    "drop_rows",
    "drop_column",
    "mean",
    "median",
    "mode",
    "constant",
}


def normalize_column_name(
    column_name: Any,
    index: int,
) -> str:
    """Normalize a column name into snake_case."""

    normalized = str(column_name).strip().lower()

    normalized = re.sub(
        r"[^a-z0-9]+",
        "_",
        normalized,
    )

    normalized = normalized.strip("_")

    if not normalized:
        normalized = f"column_{index + 1}"

    return normalized


def _generate_unique_column_names(
    columns: list[Any],
) -> tuple[list[str], dict[str, str]]:
    """Normalize column names and prevent collisions."""

    normalized_columns = []

    changes = {}

    used_names = set()

    for index, original_column in enumerate(columns):
        original_name = str(original_column)

        base_name = normalize_column_name(
            original_name,
            index,
        )

        new_name = base_name

        suffix = 2

        while new_name in used_names:
            new_name = f"{base_name}_{suffix}"
            suffix += 1

        used_names.add(new_name)

        normalized_columns.append(new_name)

        if original_name != new_name:
            mapping_key = original_name

            if mapping_key in changes:
                mapping_key = f"{original_name}[{index}]"

            changes[mapping_key] = new_name

    return normalized_columns, changes


def _strip_whitespace(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Remove leading and trailing whitespace from string values."""

    result = dataframe.copy(deep=True)

    for column in result.columns:
        if (
            pd.api.types.is_object_dtype(result[column])
            or pd.api.types.is_string_dtype(result[column])
        ):
            result[column] = result[column].map(
                lambda value: (
                    value.strip()
                    if isinstance(value, str)
                    else value
                )
            )

    return result


def _handle_missing_values(
    dataframe: pd.DataFrame,
    config: CleaningConfig,
    summary: CleaningSummary,
) -> pd.DataFrame:
    """Apply configured missing value strategies."""

    result = dataframe.copy(deep=True)

    for column, strategy in config.missing_value_strategies.items():
        if column not in result.columns:
            raise CleaningError(
                f"Missing value configuration references "
                f"unknown column: {column}"
            )

        if strategy not in SUPPORTED_MISSING_STRATEGIES:
            raise CleaningError(
                f"Unsupported missing value strategy: {strategy}"
            )

        if strategy == "leave":
            continue

        missing_count = int(result[column].isna().sum())

        if missing_count == 0:
            continue

        if strategy == "drop_rows":
            result = result.dropna(
                subset=[column]
            )

        elif strategy == "drop_column":
            result = result.drop(
                columns=[column]
            )

        elif strategy == "mean":
            if not is_numeric_dtype(result[column]):
                raise CleaningError(
                    f"Mean strategy requires a numeric column: {column}"
                )

            fill_value = result[column].mean()

            if pd.notna(fill_value):
                result[column] = result[column].fillna(
                    fill_value
                )

            else:
                summary.warnings.append(
                    f"Column '{column}' contains no usable values."
                )

        elif strategy == "median":
            if not is_numeric_dtype(result[column]):
                raise CleaningError(
                    f"Median strategy requires a numeric column: {column}"
                )

            fill_value = result[column].median()

            if pd.notna(fill_value):
                result[column] = result[column].fillna(
                    fill_value
                )

            else:
                summary.warnings.append(
                    f"Column '{column}' contains no usable values."
                )

        elif strategy == "mode":
            modes = result[column].mode(
                dropna=True
            )

            if not modes.empty:
                result[column] = result[column].fillna(
                    modes.iloc[0]
                )

            else:
                summary.warnings.append(
                    f"Column '{column}' has no mode value."
                )

        elif strategy == "constant":
            if column not in config.missing_value_fill_values:
                raise CleaningError(
                    f"Constant fill value is missing for column: {column}"
                )

            result[column] = result[column].fillna(
                config.missing_value_fill_values[column]
            )

        summary.operations_applied.append(
            f"missing_values:{column}:{strategy}"
        )

    return result


def clean_dataset(
    dataframe: pd.DataFrame,
    config: CleaningConfig | None = None,
) -> tuple[pd.DataFrame, CleaningSummary]:
    """
    Clean a dataset using configurable operations.

    The original DataFrame is never modified.

    Returns
    -------
    tuple[pd.DataFrame, CleaningSummary]
        Cleaned DataFrame and operation summary.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise CleaningError(
            "Input must be a Pandas DataFrame."
        )

    config = config or CleaningConfig()

    result = dataframe.copy(deep=True)

    summary = CleaningSummary(
        rows_before=len(result),
        columns_before=len(result.columns),
        missing_values_before=int(
            result.isna().sum().sum()
        ),
        duplicates_before=int(
            result.duplicated().sum()
        ),
    )

    try:
        if config.strip_whitespace:
            result = _strip_whitespace(result)

            summary.operations_applied.append(
                "strip_whitespace"
            )

        result = _handle_missing_values(
            dataframe=result,
            config=config,
            summary=summary,
        )

        if config.remove_duplicates:
            duplicates_before = int(
                result.duplicated().sum()
            )

            result = result.drop_duplicates(
                keep="first"
            ).copy()

            summary.duplicates_removed = (
                duplicates_before
                - int(result.duplicated().sum())
            )

            summary.operations_applied.append(
                "remove_duplicates"
            )

        if config.normalize_column_names:
            normalized_columns, changes = (
                _generate_unique_column_names(
                    list(result.columns)
                )
            )

            result.columns = normalized_columns

            summary.column_changes = changes

            summary.operations_applied.append(
                "normalize_column_names"
            )

        summary.rows_after = len(result)

        summary.columns_after = len(result.columns)

        summary.missing_values_after = int(
            result.isna().sum().sum()
        )

        logger.info(
            "Data cleaning completed: %s rows before, %s rows after.",
            summary.rows_before,
            summary.rows_after,
        )

        return result, summary

    except CleaningError:
        raise

    except Exception as exc:
        logger.exception(
            "Data cleaning failed."
        )

        raise CleaningError(
            "Unable to clean the dataset.",
            details=str(exc),
        ) from exc
