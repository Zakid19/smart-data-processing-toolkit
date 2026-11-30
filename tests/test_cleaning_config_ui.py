"""Tests for UI-side cleaning configuration construction."""

import pandas as pd
import pytest

from src.core.models import CleaningConfig
from src.cleaning.cleaner import clean_dataset
from ui.cleaning_config import (
    build_cleaning_config,
    coerce_constant_value,
    estimate_cleaning_impact,
)


def test_build_cleaning_config_uses_original_column_names():
    dataframe = pd.DataFrame({"Customer Name": ["Ayu", None]})

    config = build_cleaning_config(
        dataframe,
        missing_value_strategies={"Customer Name": "mode"},
    )

    assert isinstance(config, CleaningConfig)
    assert config.missing_value_strategies == {"Customer Name": "mode"}
    assert config.normalize_column_names is True


def test_build_cleaning_config_converts_numeric_constant():
    dataframe = pd.DataFrame({"age": pd.Series([20, None], dtype="float64")})

    config = build_cleaning_config(
        dataframe,
        missing_value_strategies={"age": "constant"},
        constant_fill_inputs={"age": "25.5"},
    )

    assert config.missing_value_fill_values["age"] == 25.5


def test_build_cleaning_config_rejects_mean_for_text_column():
    dataframe = pd.DataFrame({"name": ["Ayu", None]})

    with pytest.raises(ValueError, match="requires a numeric column"):
        build_cleaning_config(
            dataframe,
            missing_value_strategies={"name": "mean"},
        )


def test_build_cleaning_config_requires_constant_value():
    dataframe = pd.DataFrame({"age": [20.0, None]})

    with pytest.raises(ValueError, match="constant fill value is required"):
        build_cleaning_config(
            dataframe,
            missing_value_strategies={"age": "constant"},
        )


def test_coerce_constant_value_rejects_fraction_for_integer_column():
    series = pd.Series([1, None], dtype="Int64")

    with pytest.raises(ValueError, match="whole-number"):
        coerce_constant_value("2.5", series)


def test_build_cleaning_config_rejects_duplicate_column_targets():
    dataframe = pd.DataFrame([[1, None]], columns=["age", "age"])

    with pytest.raises(ValueError, match="duplicate column names"):
        build_cleaning_config(
            dataframe,
            missing_value_strategies={"age": "leave"},
        )


def test_estimate_cleaning_impact_counts_union_of_rows():
    dataframe = pd.DataFrame({
        "age": [20, None, 30, None],
        "city": [None, "Bandung", None, None],
    })
    config = CleaningConfig(
        missing_value_strategies={
            "age": "drop_rows",
            "city": "drop_rows",
        }
    )

    impact = estimate_cleaning_impact(dataframe, config)

    assert impact["rows_removed_by_missing_values"] == 4
    assert impact["columns_removed_by_missing_values"] == 0


def test_built_config_is_compatible_with_cleaning_engine_and_preserves_source():
    dataframe = pd.DataFrame({"Customer Name": [" Ayu ", None, "Budi"]})
    original = dataframe.copy(deep=True)

    config = build_cleaning_config(
        dataframe,
        strip_whitespace=True,
        normalize_column_names=True,
        missing_value_strategies={"Customer Name": "constant"},
        constant_fill_inputs={"Customer Name": "Unknown"},
    )

    cleaned, summary = clean_dataset(dataframe, config)

    assert cleaned.columns.tolist() == ["customer_name"]
    assert cleaned["customer_name"].tolist() == ["Ayu", "Unknown", "Budi"]
    pd.testing.assert_frame_equal(dataframe, original)
    assert summary.rows_before == 3
    assert summary.rows_after == 3
