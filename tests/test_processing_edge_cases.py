
"""Edge-case tests for the core processing engine."""

import math

import pandas as pd
import pytest

from src.cleaning.cleaner import clean_dataset
from src.core.models import (
    CleaningConfig,
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)
from src.core.pipeline import process_dataset
from src.transformation.transformer import transform_dataset
from src.utils.exceptions import (
    CleaningError,
    ProcessingError,
    TransformationError,
    ValidationError,
)
from src.validation.validator import validate_dataset


@pytest.mark.parametrize(
    ("strategy", "dataframe", "expected"),
    [
        ("median", pd.DataFrame({"value": [10.0, None, 30.0]}), [10.0, 20.0, 30.0]),
        (
            "mode",
            pd.DataFrame({"value": ["Jakarta", None, "Bandung", "Jakarta"]}),
            ["Jakarta", "Jakarta", "Bandung", "Jakarta"],
        ),
    ],
)
def test_cleaning_median_and_mode_fill_missing_values(
    strategy: str,
    dataframe: pd.DataFrame,
    expected: list[object],
) -> None:
    result, summary = clean_dataset(
        dataframe,
        CleaningConfig(
            strip_whitespace=False,
            normalize_column_names=False,
            missing_value_strategies={"value": strategy},
        ),
    )

    assert result["value"].tolist() == expected
    assert f"missing_values:value:{strategy}" in summary.operations_applied


def test_cleaning_all_missing_numeric_column_keeps_missing_values_and_warns() -> None:
    dataframe = pd.DataFrame({
        "amount": pd.Series(
            [float("nan"), float("nan")],
            dtype="float64",
        )
    })
    result, summary = clean_dataset(
        dataframe,
        CleaningConfig(
            strip_whitespace=False,
            normalize_column_names=False,
            missing_value_strategies={"amount": "mean"},
        ),
    )

    assert result["amount"].isna().all()
    assert summary.missing_values_after == 2
    assert any("no usable values" in warning for warning in summary.warnings)


def test_cleaning_constant_strategy_requires_fill_value() -> None:
    with pytest.raises(CleaningError, match="Constant fill value is missing"):
        clean_dataset(
            pd.DataFrame({"city": ["Jakarta", None]}),
            CleaningConfig(
                strip_whitespace=False,
                normalize_column_names=False,
                missing_value_strategies={"city": "constant"},
            ),
        )


def test_cleaning_rejects_unknown_configured_column() -> None:
    with pytest.raises(CleaningError, match="unknown column"):
        clean_dataset(
            pd.DataFrame({"name": ["Andi"]}),
            CleaningConfig(missing_value_strategies={"email": "leave"}),
        )


def test_cleaning_duplicate_removal_preserves_first_occurrence_and_reports_count() -> None:
    dataframe = pd.DataFrame(
        {"name": ["Andi", "Budi", "Andi"]},
        index=[4, 5, 6],
    )
    result, summary = clean_dataset(
        dataframe,
        CleaningConfig(
            strip_whitespace=False,
            normalize_column_names=False,
            remove_duplicates=True,
        ),
    )

    assert result["name"].tolist() == ["Andi", "Budi"]
    assert result.index.tolist() == [4, 5]
    assert summary.duplicates_removed == 1


def test_validation_skips_optional_missing_values_for_non_null_rules() -> None:
    dataframe = pd.DataFrame(
        {
            "email": [None, "valid@example.com"],
            "age": [None, 25],
            "status": [None, "active"],
            "created_at": [None, "22/11/2026"],
        }
    )
    result = validate_dataset(
        dataframe,
        ValidationConfig(
            data_types={"age": "integer"},
            email_columns=["email"],
            numeric_min={"age": 0},
            allowed_values={"status": ["active", "inactive"]},
            date_formats={"created_at": "%d/%m/%Y"},
        ),
    )

    assert len(result.valid_dataframe) == 2
    assert result.invalid_dataframe.empty
    assert result.summary["total_errors"] == 0


def test_validation_rejects_boolean_as_integer() -> None:
    result = validate_dataset(
        pd.DataFrame({"quantity": [True, 2]}),
        ValidationConfig(data_types={"quantity": "integer"}),
    )

    assert result.invalid_dataframe["quantity"].tolist() == [True]
    assert result.errors[0]["rule"] == "data_type"


@pytest.mark.parametrize(
    "value",
    [float("inf"), float("-inf")],
)
def test_validation_rejects_non_finite_numeric_values(value: float) -> None:
    result = validate_dataset(
        pd.DataFrame({"amount": [value]}),
        ValidationConfig(data_types={"amount": "float"}),
    )

    assert len(result.invalid_dataframe) == 1
    assert result.errors[0]["rule"] == "data_type"


def test_validation_treats_nan_as_missing_not_as_a_type_error() -> None:
    result = validate_dataset(
        pd.DataFrame({"amount": [float("nan")]}),
        ValidationConfig(data_types={"amount": "float"}),
    )

    assert len(result.valid_dataframe) == 1
    assert result.invalid_dataframe.empty


@pytest.mark.parametrize(
    "config",
    [
        ValidationConfig(numeric_min={"age": math.inf}),
        ValidationConfig(numeric_max={"age": math.nan}),
        ValidationConfig(
            numeric_min={"age": 18},
            numeric_max={"age": 17},
        ),
    ],
)
def test_validation_rejects_invalid_numeric_bound_configuration(
    config: ValidationConfig,
) -> None:
    with pytest.raises(ValidationError):
        validate_dataset(pd.DataFrame({"age": [20]}), config)


def test_validation_keeps_duplicate_index_rows_separate_in_both_outputs() -> None:
    dataframe = pd.DataFrame(
        {"age": [-1, 20, -2]},
        index=[7, 7, 8],
    )
    result = validate_dataset(
        dataframe,
        ValidationConfig(numeric_min={"age": 0}),
    )

    assert result.invalid_dataframe["age"].tolist() == [-1, -2]
    assert result.invalid_dataframe.index.tolist() == [7, 8]
    assert result.valid_dataframe["age"].tolist() == [20]
    assert result.valid_dataframe.index.tolist() == [7]


def test_transformation_float_conversion_preserves_invalid_values() -> None:
    dataframe = pd.DataFrame({"amount": ["12.5", "unknown", None]})
    result, summary = transform_dataset(
        dataframe,
        TransformationConfig(dtype_conversions={"amount": "float64"}),
    )

    assert result["amount"].iloc[0] == 12.5
    assert result["amount"].iloc[1] == "unknown"
    assert pd.isna(result["amount"].iloc[2])
    assert len(summary.warnings) == 1


def test_transformation_boolean_conversion_preserves_invalid_and_missing_values() -> None:
    dataframe = pd.DataFrame({
        "active": ["yes", "maybe", None, 1, 0]
    })
    result, summary = transform_dataset(
        dataframe,
        TransformationConfig(dtype_conversions={"active": "boolean"}),
    )

    assert result["active"].iloc[0] == True
    assert result["active"].iloc[1] == "maybe"
    assert pd.isna(result["active"].iloc[2])
    assert result["active"].iloc[3] == True
    assert result["active"].iloc[4] == False
    assert len(summary.warnings) == 1


def test_transformation_preserves_missing_date_values() -> None:
    result, summary = transform_dataset(
        pd.DataFrame({"created_at": ["22/11/2026", None]}),
        TransformationConfig(
            dtype_conversions={"created_at": "datetime"},
            date_formats={"created_at": "%d/%m/%Y"},
        ),
    )

    assert pd.notna(result["created_at"].iloc[0])
    assert pd.isna(result["created_at"].iloc[1])
    assert summary.warnings == []


def test_transformation_rejects_unknown_column_reference() -> None:
    with pytest.raises(TransformationError, match="unknown columns"):
        transform_dataset(
            pd.DataFrame({"name": ["Andi"]}),
            TransformationConfig(numeric_rounding={"age": 0}),
        )


def test_transformation_rejects_multiplier_for_non_numeric_column() -> None:
    with pytest.raises(TransformationError, match="numeric column"):
        transform_dataset(
            pd.DataFrame({"price": ["100", "200"]}),
            TransformationConfig(numeric_multipliers={"price": 2}),
        )


def test_transformation_rejects_negative_rounding_precision() -> None:
    with pytest.raises(TransformationError, match="cannot be negative"):
        transform_dataset(
            pd.DataFrame({"price": [10.25]}),
            TransformationConfig(numeric_rounding={"price": -1}),
        )


def test_pipeline_wraps_stage_errors_and_keeps_input_unchanged() -> None:
    dataframe = pd.DataFrame({
        "name": ["Andi"],
        "age": ["23"],
    })
    original = dataframe.copy(deep=True)

    with pytest.raises(
        ProcessingError,
        match="Dataset processing failed",
    ):
        process_dataset(
            dataframe,
            ProcessingConfig(
                transformation=TransformationConfig(
                    numeric_rounding={"missing_column": 0},
                ),
            ),
        )

    pd.testing.assert_frame_equal(dataframe, original)


def test_pipeline_retains_all_rows_when_final_validation_marks_records_invalid() -> None:
    dataframe = pd.DataFrame({"age": ["20", "invalid", "30"]})
    result = process_dataset(
        dataframe,
        ProcessingConfig(
            cleaning=CleaningConfig(
                strip_whitespace=False,
                normalize_column_names=False,
            ),
            validation=ValidationConfig(
                data_types={"age": "integer"},
            ),
            transformation=TransformationConfig(
                dtype_conversions={"age": "Int64"},
            ),
        ),
    )

    assert len(result.processed_dataframe) == 3
    assert len(result.valid_dataframe) == 2
    assert len(result.invalid_dataframe) == 1
    assert result.invalid_dataframe["age"].iloc[0] == "invalid"
    assert result.initial_validation_result.summary["invalid_records"] == 1
    assert result.final_validation_result.summary["invalid_records"] == 1
