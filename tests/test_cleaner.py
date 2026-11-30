"""Unit tests for data cleaning."""

import pandas as pd
import pytest

from src.cleaning.cleaner import clean_dataset
from src.core.models import CleaningConfig
from src.utils.exceptions import CleaningError


def test_strip_whitespace() -> None:
    """Cleaner must remove leading and trailing whitespace."""

    dataframe = pd.DataFrame(
        {"name": [" Andi ", "Budi "]}
    )

    result, _ = clean_dataset(dataframe)

    assert result["name"].tolist() == ["Andi", "Budi"]


def test_normalize_column_names() -> None:
    """Cleaner must normalize column names."""

    dataframe = pd.DataFrame(
        {
            "Customer Name": ["Andi"],
            "TOTAL PRICE": [15000],
        }
    )

    result, summary = clean_dataset(dataframe)

    assert list(result.columns) == [
        "customer_name",
        "total_price",
    ]

    assert "normalize_column_names" in summary.operations_applied


def test_resolve_normalized_column_collisions() -> None:
    """Cleaner must generate unique normalized column names."""

    dataframe = pd.DataFrame(
        [["Andi", "Jakarta"]],
        columns=["Customer Name", "customer-name"],
    )

    result, _ = clean_dataset(dataframe)

    assert list(result.columns) == [
        "customer_name",
        "customer_name_2",
    ]


def test_remove_duplicates() -> None:
    """Cleaner must remove duplicate records when configured."""

    dataframe = pd.DataFrame(
        {
            "id": [1, 2, 2],
            "name": ["Andi", "Budi", "Budi"],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        remove_duplicates=True,
    )

    result, summary = clean_dataset(
        dataframe,
        config,
    )

    assert len(result) == 2

    assert summary.duplicates_removed == 1


def test_fill_missing_values_with_mean() -> None:
    """Cleaner must fill numeric missing values using mean."""

    dataframe = pd.DataFrame(
        {
            "age": [20.0, 30.0, None],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        missing_value_strategies={
            "age": "mean",
        },
    )

    result, summary = clean_dataset(
        dataframe,
        config,
    )

    assert result["age"].iloc[2] == 25.0

    assert summary.missing_values_after == 0


def test_fill_missing_values_with_constant() -> None:
    """Cleaner must support constant filling."""

    dataframe = pd.DataFrame(
        {
            "city": ["Jakarta", None],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        missing_value_strategies={
            "city": "constant",
        },
        missing_value_fill_values={
            "city": "Unknown",
        },
    )

    result, _ = clean_dataset(
        dataframe,
        config,
    )

    assert result["city"].iloc[1] == "Unknown"


def test_drop_rows_with_missing_values() -> None:
    """Cleaner must remove rows containing configured missing values."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", None, "Citra"],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        missing_value_strategies={
            "name": "drop_rows",
        },
    )

    result, _ = clean_dataset(
        dataframe,
        config,
    )

    assert len(result) == 2


def test_drop_column_with_missing_values() -> None:
    """Cleaner must remove configured columns."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", "Budi"],
            "email": ["andi@example.com", None],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        missing_value_strategies={
            "email": "drop_column",
        },
    )

    result, _ = clean_dataset(
        dataframe,
        config,
    )

    assert list(result.columns) == ["name"]


def test_reject_invalid_missing_strategy() -> None:
    """Cleaner must reject unsupported strategies."""

    dataframe = pd.DataFrame(
        {"age": [20, None]}
    )

    config = CleaningConfig(
        missing_value_strategies={
            "age": "invalid_strategy",
        }
    )

    with pytest.raises(CleaningError):
        clean_dataset(dataframe, config)


def test_reject_mean_on_non_numeric_column() -> None:
    """Mean strategy must only work with numeric columns."""

    dataframe = pd.DataFrame(
        {"city": ["Jakarta", None]}
    )

    config = CleaningConfig(
        missing_value_strategies={
            "city": "mean",
        }
    )

    with pytest.raises(CleaningError):
        clean_dataset(dataframe, config)


def test_cleaning_preserves_original_dataframe() -> None:
    """Cleaning must not modify the original DataFrame."""

    dataframe = pd.DataFrame(
        {
            "Customer Name": [" Andi ", None],
            "age": [23, 25],
        }
    )

    original = dataframe.copy(deep=True)

    clean_dataset(dataframe)

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_cleaning_summary() -> None:
    """Cleaning summary must contain correct dimensions."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", "Budi", "Budi"],
        }
    )

    config = CleaningConfig(
        strip_whitespace=False,
        normalize_column_names=False,
        remove_duplicates=True,
    )

    _, summary = clean_dataset(
        dataframe,
        config,
    )

    assert summary.rows_before == 3

    assert summary.rows_after == 2

    assert summary.columns_before == 1

    assert summary.columns_after == 1
