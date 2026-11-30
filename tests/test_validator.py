"""Unit tests for dataset validation."""

import pandas as pd
import pytest

from src.core.models import ValidationConfig
from src.utils.exceptions import ValidationError
from src.validation.validator import validate_dataset


def test_validate_valid_dataset() -> None:
    """Validator must accept valid records."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", "Budi"],
            "age": [23, 25],
        }
    )

    config = ValidationConfig(
        required_columns=["name", "age"],
        not_null_columns=["name"],
        data_types={
            "name": "string",
            "age": "integer",
        },
        numeric_min={
            "age": 0,
        },
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.valid_dataframe) == 2

    assert result.invalid_dataframe.empty

    assert result.summary["total_errors"] == 0


def test_validate_missing_required_column() -> None:
    """Validator must reject missing required columns."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi"],
        }
    )

    config = ValidationConfig(
        required_columns=["name", "email"],
    )

    with pytest.raises(ValidationError):
        validate_dataset(
            dataframe,
            config,
        )


def test_validate_not_null_constraint() -> None:
    """Validator must identify missing required values."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", None],
        }
    )

    config = ValidationConfig(
        not_null_columns=["name"],
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.valid_dataframe) == 1

    assert len(result.invalid_dataframe) == 1

    assert result.errors[0]["rule"] == "not_null"


def test_validate_integer_data_type() -> None:
    """Validator must identify invalid integer values."""

    dataframe = pd.DataFrame(
        {
            "age": [23, "invalid", 25],
        }
    )

    config = ValidationConfig(
        data_types={
            "age": "integer",
        }
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.invalid_dataframe) == 1

    assert result.errors[0]["rule"] == "data_type"


def test_validate_email_format() -> None:
    """Validator must identify invalid email addresses."""

    dataframe = pd.DataFrame(
        {
            "email": [
                "andi@example.com",
                "invalid-email",
                "budi@example.com",
            ],
        }
    )

    config = ValidationConfig(
        email_columns=["email"],
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.valid_dataframe) == 2

    assert len(result.invalid_dataframe) == 1

    assert result.errors[0]["rule"] == "email_format"


def test_validate_numeric_minimum() -> None:
    """Validator must enforce numeric minimum values."""

    dataframe = pd.DataFrame(
        {
            "age": [20, -5, 30],
        }
    )

    config = ValidationConfig(
        numeric_min={
            "age": 0,
        }
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.invalid_dataframe) == 1

    assert result.errors[0]["rule"] == "numeric_min"


def test_validate_numeric_maximum() -> None:
    """Validator must enforce numeric maximum values."""

    dataframe = pd.DataFrame(
        {
            "age": [20, 150, 30],
        }
    )

    config = ValidationConfig(
        numeric_max={
            "age": 100,
        }
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.invalid_dataframe) == 1

    assert result.errors[0]["rule"] == "numeric_max"


def test_validate_allowed_values() -> None:
    """Validator must enforce allowed categorical values."""

    dataframe = pd.DataFrame(
        {
            "city": [
                "Jakarta",
                "Bandung",
                "Unknown",
            ],
        }
    )

    config = ValidationConfig(
        allowed_values={
            "city": ["Jakarta", "Bandung"],
        }
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.invalid_dataframe) == 1


def test_validate_date_format() -> None:
    """Validator must check explicit date formats."""

    dataframe = pd.DataFrame(
        {
            "created_at": [
                "22/11/2026",
                "invalid-date",
            ],
        }
    )

    config = ValidationConfig(
        data_types={
            "created_at": "datetime",
        },
        date_formats={
            "created_at": "%d/%m/%Y",
        },
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.valid_dataframe) == 1

    assert len(result.invalid_dataframe) == 1


def test_validation_multiple_errors_per_record() -> None:
    """A single record may contain multiple validation errors."""

    dataframe = pd.DataFrame(
        {
            "name": [None],
            "age": [-5],
        }
    )

    config = ValidationConfig(
        not_null_columns=["name"],
        numeric_min={
            "age": 0,
        },
    )

    result = validate_dataset(
        dataframe,
        config,
    )

    assert len(result.invalid_dataframe) == 1

    assert len(result.errors) == 2


def test_validation_preserves_original_dataframe() -> None:
    """Validation must not modify the original DataFrame."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi", None],
            "age": [23, -5],
        }
    )

    original = dataframe.copy(deep=True)

    validate_dataset(
        dataframe,
        ValidationConfig(
            not_null_columns=["name"],
            numeric_min={"age": 0},
        ),
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_validation_handles_duplicate_index_labels() -> None:
    """Duplicate index labels must not mix valid and invalid records."""

    dataframe = pd.DataFrame(
        {
            "age": [-5, 25],
        },
        index=[0, 0],
    )

    result = validate_dataset(
        dataframe,
        ValidationConfig(
            numeric_min={"age": 0},
        ),
    )

    assert len(result.invalid_dataframe) == 1

    assert len(result.valid_dataframe) == 1

    assert result.errors[0]["row_position"] == 0


def test_reject_unknown_validation_column() -> None:
    """Validator must reject rules referencing unknown columns."""

    dataframe = pd.DataFrame(
        {
            "name": ["Andi"],
        }
    )

    config = ValidationConfig(
        not_null_columns=["email"],
    )

    with pytest.raises(ValidationError):
        validate_dataset(
            dataframe,
            config,
        )
