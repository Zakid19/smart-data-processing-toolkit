"""Unit tests for data transformation."""

import pandas as pd
import pytest

from src.core.models import TransformationConfig
from src.transformation.transformer import transform_dataset
from src.utils.exceptions import TransformationError


def test_convert_numeric_to_integer() -> None:
    dataframe = pd.DataFrame(
        {"age": ["23", "25", "30"]}
    )

    config = TransformationConfig(
        dtype_conversions={"age": "int64"}
    )

    result, _ = transform_dataset(dataframe, config)

    assert str(result["age"].dtype) == "int64"

    assert result["age"].tolist() == [23, 25, 30]


def test_convert_numeric_to_nullable_integer() -> None:
    dataframe = pd.DataFrame(
        {"age": ["23", None, "30"]}
    )

    config = TransformationConfig(
        dtype_conversions={"age": "Int64"}
    )

    result, _ = transform_dataset(dataframe, config)

    assert str(result["age"].dtype) == "Int64"

    assert result["age"].iloc[0] == 23

    assert pd.isna(result["age"].iloc[1])


def test_preserve_unconvertible_integer_values() -> None:
    dataframe = pd.DataFrame(
        {"age": ["23", "invalid", "30"]}
    )

    config = TransformationConfig(
        dtype_conversions={"age": "Int64"}
    )

    result, summary = transform_dataset(dataframe, config)

    assert result["age"].iloc[0] == 23

    assert result["age"].iloc[1] == "invalid"

    assert result["age"].iloc[2] == 30

    assert len(summary.warnings) == 1


def test_preserve_fractional_values_during_integer_conversion() -> None:
    dataframe = pd.DataFrame(
        {"age": [23.0, 25.5]}
    )

    config = TransformationConfig(
        dtype_conversions={"age": "int64"}
    )

    result, summary = transform_dataset(dataframe, config)

    assert result["age"].iloc[0] == 23

    assert result["age"].iloc[1] == 25.5

    assert len(summary.warnings) == 1


def test_category_standardization() -> None:
    dataframe = pd.DataFrame(
        {
            "city": [
                "JAKARTA",
                "jakarta",
                "Bandung",
            ]
        }
    )

    config = TransformationConfig(
        category_mappings={
            "city": {
                "JAKARTA": "Jakarta",
                "jakarta": "Jakarta",
            }
        }
    )

    result, _ = transform_dataset(dataframe, config)

    assert result["city"].tolist() == [
        "Jakarta",
        "Jakarta",
        "Bandung",
    ]


def test_convert_date_with_explicit_format() -> None:
    dataframe = pd.DataFrame(
        {
            "created_at": [
                "22/11/2026",
                "23/11/2026",
            ]
        }
    )

    config = TransformationConfig(
        dtype_conversions={
            "created_at": "datetime",
        },
        date_formats={
            "created_at": "%d/%m/%Y",
        },
    )

    result, _ = transform_dataset(dataframe, config)

    assert pd.api.types.is_datetime64_any_dtype(
        result["created_at"]
    )


def test_preserve_invalid_date_values() -> None:
    dataframe = pd.DataFrame(
        {
            "created_at": [
                "22/11/2026",
                "invalid-date",
            ]
        }
    )

    config = TransformationConfig(
        dtype_conversions={
            "created_at": "datetime",
        },
        date_formats={
            "created_at": "%d/%m/%Y",
        },
    )

    result, summary = transform_dataset(dataframe, config)

    assert result["created_at"].iloc[1] == "invalid-date"

    assert len(summary.warnings) == 1


def test_numeric_multiplier() -> None:
    dataframe = pd.DataFrame(
        {"price": [100, 200, 300]}
    )

    config = TransformationConfig(
        numeric_multipliers={
            "price": 2.0,
        }
    )

    result, _ = transform_dataset(dataframe, config)

    assert result["price"].tolist() == [
        200,
        400,
        600,
    ]


def test_numeric_rounding() -> None:
    dataframe = pd.DataFrame(
        {"price": [10.123, 20.456]}
    )

    config = TransformationConfig(
        numeric_rounding={
            "price": 2,
        }
    )

    result, _ = transform_dataset(dataframe, config)

    assert result["price"].tolist() == [
        10.12,
        20.46,
    ]


def test_boolean_conversion() -> None:
    dataframe = pd.DataFrame(
        {
            "active": [
                "yes",
                "no",
                "true",
                "false",
            ]
        }
    )

    config = TransformationConfig(
        dtype_conversions={
            "active": "boolean",
        }
    )

    result, _ = transform_dataset(dataframe, config)

    assert result["active"].tolist() == [
        True,
        False,
        True,
        False,
    ]


def test_rename_columns() -> None:
    dataframe = pd.DataFrame(
        {
            "customer_name": ["Andi"],
        }
    )

    config = TransformationConfig(
        rename_columns={
            "customer_name": "name",
        }
    )

    result, _ = transform_dataset(dataframe, config)

    assert list(result.columns) == ["name"]


def test_drop_columns() -> None:
    dataframe = pd.DataFrame(
        {
            "name": ["Andi"],
            "age": [23],
        }
    )

    config = TransformationConfig(
        drop_columns=["age"]
    )

    result, _ = transform_dataset(dataframe, config)

    assert list(result.columns) == ["name"]


def test_reject_duplicate_renamed_columns() -> None:
    dataframe = pd.DataFrame(
        {
            "name": ["Andi"],
            "customer_name": ["Budi"],
        }
    )

    config = TransformationConfig(
        rename_columns={
            "customer_name": "name",
        }
    )

    with pytest.raises(TransformationError):
        transform_dataset(dataframe, config)


def test_reject_ambiguous_date_conversion() -> None:
    dataframe = pd.DataFrame(
        {
            "date": ["01/02/2026"],
        }
    )

    config = TransformationConfig(
        dtype_conversions={
            "date": "datetime",
        }
    )

    with pytest.raises(TransformationError):
        transform_dataset(dataframe, config)


def test_transformation_preserves_original() -> None:
    dataframe = pd.DataFrame(
        {
            "age": ["23", "25"],
        }
    )

    original = dataframe.copy(deep=True)

    transform_dataset(
        dataframe,
        TransformationConfig(
            dtype_conversions={
                "age": "int64",
            }
        ),
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )
