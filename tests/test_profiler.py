"""Unit tests for dataset profiling."""

import pandas as pd
import pytest

from src.profiling.profiler import profile_dataset
from src.utils.exceptions import ProfilingError


def test_profile_dataset_summary() -> None:
    """Profiler must calculate dataset dimensions correctly."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", "Budi", "Citra"],
            "age": [23, 25, 27],
        }
    )

    result = profile_dataset(dataframe)

    summary = result["dataset_summary"]

    assert summary["total_rows"] == 3

    assert summary["total_columns"] == 2

    assert summary["total_cells"] == 6

    assert summary["total_missing_values"] == 0

    assert summary["duplicate_rows"] == 0


def test_detect_missing_values() -> None:
    """Profiler must identify missing values."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", None, "Citra"],
            "age": [23, 25, None],
        }
    )

    result = profile_dataset(dataframe)

    summary = result["dataset_summary"]

    assert summary["total_missing_values"] == 2

    assert result["missing_values_by_column"]["name"] == 1

    assert result["missing_values_by_column"]["age"] == 1


def test_detect_duplicate_records() -> None:
    """Profiler must detect exact duplicate rows."""

    dataframe = pd.DataFrame(
        {
            "id": [1, 2, 2, 3],
            "name": ["Andi", "Budi", "Budi", "Citra"],
        }
    )

    result = profile_dataset(dataframe)

    assert result["dataset_summary"]["duplicate_rows"] == 1


def test_calculate_unique_values() -> None:
    """Profiler must calculate unique values per column."""

    dataframe = pd.DataFrame(
        {
            "city": [
                "Jakarta",
                "Bandung",
                "Jakarta",
                None,
            ]
        }
    )

    result = profile_dataset(dataframe)

    column = result["column_profiles"][0]

    assert column["unique_count"] == 2

    assert column["missing_count"] == 1


def test_profile_empty_dataset() -> None:
    """Profiler must handle empty datasets safely."""

    dataframe = pd.DataFrame(
        columns=["id", "name"]
    )

    result = profile_dataset(dataframe)

    assert result["dataset_summary"]["total_rows"] == 0

    assert result["dataset_summary"]["total_columns"] == 2

    assert result["dataset_summary"]["total_missing_values"] == 0


def test_profile_dataset_without_columns() -> None:
    """Profiler must handle a DataFrame without columns."""

    dataframe = pd.DataFrame()

    result = profile_dataset(dataframe)

    assert result["dataset_summary"]["total_rows"] == 0

    assert result["dataset_summary"]["total_columns"] == 0


def test_reject_non_dataframe_input() -> None:
    """Profiler must reject non-DataFrame inputs."""

    with pytest.raises(ProfilingError):
        profile_dataset(
            {"name": ["Andi"]}
        )


def test_profiling_does_not_modify_source() -> None:
    """Profiling must preserve the original DataFrame."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", None],
            "age": [23, 25],
        }
    )

    original = dataframe.copy(deep=True)

    profile_dataset(dataframe)

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )
