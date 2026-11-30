"""Dataset profiling and quality analysis."""

from typing import Any

import numpy as np
import pandas as pd

from src.utils.exceptions import ProfilingError
from src.utils.logger import logger


def _convert_scalar(value: Any) -> Any:
    """Convert NumPy and Pandas scalar values to Python values."""

    if value is None:
        return None

    if isinstance(value, np.generic):
        value = value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, float) and np.isnan(value):
        return None

    if pd.isna(value):
        return None

    return value


def _get_descriptive_statistics(
    dataframe: pd.DataFrame,
) -> dict[str, dict[str, Any]]:
    """Generate descriptive statistics."""

    if dataframe.empty:
        return {}

    try:
        statistics = dataframe.describe(
            include="all",
            datetime_is_numeric=True,
        )

    except TypeError:
        statistics = dataframe.describe(
            include="all"
        )

    except Exception as exc:
        logger.warning(
            "Unable to generate descriptive statistics: %s",
            exc,
        )

        return {}

    result: dict[str, dict[str, Any]] = {}

    for column in statistics.columns:
        result[str(column)] = {
            str(index): _convert_scalar(value)
            for index, value in statistics[column].items()
        }

    return result


def profile_dataset(
    dataframe: pd.DataFrame,
) -> dict[str, Any]:
    """
    Generate a comprehensive dataset profile.

    The input DataFrame is never modified.

    Returns
    -------
    dict
        Dataset-level and column-level profiling information.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise ProfilingError(
            "Input must be a Pandas DataFrame."
        )

    try:
        rows, columns = dataframe.shape

        missing_by_column = (
            dataframe.isna()
            .sum()
            .to_dict()
        )

        total_missing = int(
            dataframe.isna().sum().sum()
        )

        duplicate_rows = int(
            dataframe.duplicated().sum()
        )

        column_profiles = []

        for column in dataframe.columns:
            series = dataframe[column]

            missing_count = int(series.isna().sum())

            non_null_count = int(series.notna().sum())

            unique_count = int(series.nunique(dropna=True))

            missing_percentage = (
                (missing_count / rows) * 100
                if rows > 0
                else 0.0
            )

            sample_values = [
                _convert_scalar(value)
                for value in series.dropna().head(5).tolist()
            ]

            column_profiles.append(
                {
                    "column_name": str(column),
                    "data_type": str(series.dtype),
                    "non_null_count": non_null_count,
                    "missing_count": missing_count,
                    "missing_percentage": round(
                        missing_percentage,
                        2,
                    ),
                    "unique_count": unique_count,
                    "sample_values": sample_values,
                }
            )

        duplicate_percentage = (
            (duplicate_rows / rows) * 100
            if rows > 0
            else 0.0
        )

        missing_percentage = (
            (total_missing / (rows * columns)) * 100
            if rows > 0 and columns > 0
            else 0.0
        )

        result = {
            "dataset_summary": {
                "total_rows": rows,
                "total_columns": columns,
                "total_cells": rows * columns,
                "total_missing_values": total_missing,
                "missing_percentage": round(
                    missing_percentage,
                    2,
                ),
                "duplicate_rows": duplicate_rows,
                "duplicate_percentage": round(
                    duplicate_percentage,
                    2,
                ),
                "empty_rows": int(
                    dataframe.isna().all(axis=1).sum()
                ) if columns > 0 else 0,
                "empty_columns": int(
                    dataframe.isna().all(axis=0).sum()
                ),
            },
            "missing_values_by_column": {
                str(column): int(count)
                for column, count in missing_by_column.items()
            },
            "column_profiles": column_profiles,
            "descriptive_statistics": _get_descriptive_statistics(
                dataframe
            ),
        }

        logger.info(
            "Dataset profiling completed: %s rows, %s columns.",
            rows,
            columns,
        )

        return result

    except ProfilingError:
        raise

    except Exception as exc:
        logger.exception(
            "Dataset profiling failed."
        )

        raise ProfilingError(
            "Unable to profile the dataset.",
            details=str(exc),
        ) from exc
