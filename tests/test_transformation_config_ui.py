
"""Tests for pure transformation configuration UI helpers."""

import pandas as pd
import pytest

from src.cleaning.cleaner import clean_dataset
from src.core.models import CleaningConfig, TransformationConfig
from src.transformation.transformer import transform_dataset
from ui.transformation_config import (
    build_transformation_config,
    parse_category_mapping_text,
)


def test_parse_category_mapping_text():
    assert parse_category_mapping_text(
        "JAKARTA => Jakarta\njakarta => Jakarta"
    ) == {
        "JAKARTA": "Jakarta",
        "jakarta": "Jakarta",
    }


def test_parse_category_mapping_rejects_invalid_line():
    with pytest.raises(ValueError, match="must use"):
        parse_category_mapping_text("JAKARTA = Jakarta")


def test_parse_category_mapping_rejects_duplicate_source():
    with pytest.raises(ValueError, match="Duplicate category mapping"):
        parse_category_mapping_text(
            "Jakarta => Jakarta\nJakarta => JKT"
        )


def test_build_transformation_config_creates_all_operations():
    dataframe = pd.DataFrame(
        {
            "Customer Age": [20, 30],
            "Price": [10.123, 20.456],
            "City": ["JAKARTA", "jakarta"],
            "Created At": ["22/11/2026", "23/11/2026"],
            "Temporary Field": ["x", "y"],
        }
    )

    config = build_transformation_config(
        dataframe,
        dtype_conversions={
            "customer_age": "Int64",
            "created_at": "datetime",
        },
        category_mapping_inputs={
            "city": "JAKARTA => Jakarta\njakarta => Jakarta",
        },
        date_format_inputs={
            "created_at": "%d/%m/%Y",
        },
        numeric_rounding_inputs={
            "price": "2",
        },
        numeric_multiplier_inputs={
            "price": "1000",
        },
        rename_inputs={
            "customer_age": "age",
        },
        drop_columns=["temporary_field"],
    )

    assert isinstance(config, TransformationConfig)

    assert config.dtype_conversions == {
        "customer_age": "Int64",
        "created_at": "datetime",
    }

    assert config.category_mappings == {
        "city": {
            "JAKARTA": "Jakarta",
            "jakarta": "Jakarta",
        }
    }

    assert config.date_formats == {
        "created_at": "%d/%m/%Y",
    }

    assert config.numeric_rounding == {
        "price": 2,
    }

    assert config.numeric_multipliers == {
        "price": 1000.0,
    }

    assert config.rename_columns == {
        "customer_age": "age",
    }

    assert config.drop_columns == [
        "temporary_field",
    ]


def test_build_transformation_config_uses_post_cleaning_columns():
    dataframe = pd.DataFrame(
        {"Customer Age": ["20", "30"]}
    )

    cleaning = CleaningConfig(
        normalize_column_names=True
    )

    config = build_transformation_config(
        dataframe,
        cleaning,
        dtype_conversions={
            "customer_age": "Int64",
        },
    )

    assert config.dtype_conversions == {
        "customer_age": "Int64",
    }


def test_build_transformation_config_rejects_unknown_columns():
    dataframe = pd.DataFrame(
        {"Age": [20, 30]}
    )

    with pytest.raises(
        ValueError,
        match="unknown post-cleaning columns",
    ):
        build_transformation_config(
            dataframe,
            dtype_conversions={
                "unknown": "int64",
            },
        )


def test_build_transformation_config_rejects_unsupported_dtype():
    dataframe = pd.DataFrame(
        {"Age": [20, 30]}
    )

    with pytest.raises(
        ValueError,
        match="Unsupported target data type",
    ):
        build_transformation_config(
            dataframe,
            dtype_conversions={
                "age": "decimal",
            },
        )


def test_build_transformation_config_requires_explicit_date_format():
    dataframe = pd.DataFrame(
        {"Created At": ["22/11/2026"]}
    )

    with pytest.raises(
        ValueError,
        match="explicit date format is required",
    ):
        build_transformation_config(
            dataframe,
            dtype_conversions={
                "created_at": "datetime",
            },
        )


def test_build_transformation_config_rejects_non_finite_multiplier():
    dataframe = pd.DataFrame(
        {"Price": [10, 20]}
    )

    with pytest.raises(
        ValueError,
        match="must be finite",
    ):
        build_transformation_config(
            dataframe,
            numeric_multiplier_inputs={
                "price": "inf",
            },
        )


def test_build_transformation_config_rejects_negative_rounding():
    dataframe = pd.DataFrame(
        {"Price": [10.1, 20.2]}
    )

    with pytest.raises(
        ValueError,
        match="cannot be negative",
    ):
        build_transformation_config(
            dataframe,
            numeric_rounding_inputs={
                "price": "-1",
            },
        )


def test_build_transformation_config_rejects_rename_collision():
    dataframe = pd.DataFrame(
        {
            "Name": ["A"],
            "Customer Name": ["B"],
        }
    )

    with pytest.raises(
        ValueError,
        match="duplicate column names",
    ):
        build_transformation_config(
            dataframe,
            rename_inputs={
                "customer_name": "name",
            },
        )


def test_build_transformation_config_rejects_rename_and_drop_same_column():
    dataframe = pd.DataFrame(
        {"Name": ["A"]}
    )

    with pytest.raises(
        ValueError,
        match="cannot be renamed and dropped",
    ):
        build_transformation_config(
            dataframe,
            rename_inputs={
                "name": "full_name",
            },
            drop_columns=["name"],
        )


def test_build_transformation_config_requires_numeric_source_or_conversion():
    dataframe = pd.DataFrame(
        {"Price": ["10", "20"]}
    )

    with pytest.raises(
        ValueError,
        match="requires a numeric source column",
    ):
        build_transformation_config(
            dataframe,
            numeric_multiplier_inputs={
                "price": "2",
            },
        )


def test_build_transformation_config_allows_numeric_conversion_before_multiplier():
    dataframe = pd.DataFrame(
        {"Price": ["10", "20"]}
    )

    config = build_transformation_config(
        dataframe,
        dtype_conversions={
            "price": "float64",
        },
        numeric_multiplier_inputs={
            "price": "2",
        },
    )

    assert config.numeric_multipliers == {
        "price": 2.0,
    }


def test_build_transformation_config_rejects_category_dtype_with_mapping():
    dataframe = pd.DataFrame(
        {"City": ["Jakarta", "Bandung"]}
    )

    with pytest.raises(
        ValueError,
        match="cannot be combined with category dtype",
    ):
        build_transformation_config(
            dataframe,
            dtype_conversions={
                "city": "category",
            },
            category_mapping_inputs={
                "city": "Jakarta => JKT",
            },
        )


def test_transformation_config_from_ui_helper_integrates_with_engine():
    dataframe = pd.DataFrame(
        {
            "Customer Age": ["20", "30"],
            "Price": [10.123, 20.456],
            "City": ["JAKARTA", "jakarta"],
        }
    )

    cleaning_config = CleaningConfig()

    cleaned, _ = clean_dataset(
        dataframe,
        cleaning_config,
    )

    config = build_transformation_config(
        dataframe,
        cleaning_config,
        dtype_conversions={
            "customer_age": "Int64",
        },
        category_mapping_inputs={
            "city": "JAKARTA => Jakarta\njakarta => Jakarta",
        },
        numeric_rounding_inputs={
            "price": "2",
        },
        rename_inputs={
            "customer_age": "age",
        },
    )

    result, summary = transform_dataset(
        cleaned,
        config,
    )

    assert result["age"].tolist() == [20, 30]

    assert result["city"].tolist() == [
        "Jakarta",
        "Jakarta",
    ]

    assert result["price"].tolist() == [
        10.12,
        20.46,
    ]

    assert summary.operations_applied

    assert dataframe.columns.tolist() == [
        "Customer Age",
        "Price",
        "City",
    ]
