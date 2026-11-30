"""Tests for pure processing-result presentation helpers."""

import pandas as pd
import pytest

from src.core.models import (
    ProcessingResult,
    ValidationResult,
)
from ui.result_helpers import (
    build_result_datasets,
    build_result_overview,
    build_validation_errors_dataframe,
)


def make_result():
    processed = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "email": [
                "a@x.com",
                "bad",
                "c@x.com",
            ],
        }
    )

    valid = processed.iloc[[0, 2]].copy()
    invalid = processed.iloc[[1]].copy()

    validation = ValidationResult(
        valid_dataframe=valid,
        invalid_dataframe=invalid,
        errors=[
            {
                "row_position": 1,
                "row_index": 1,
                "column": "email",
                "rule": "email",
                "message": "Invalid email address.",
                "value": "bad",
            }
        ],
        summary={
            "valid_records": 2,
            "invalid_records": 1,
            "total_errors": 1,
        },
    )

    return ProcessingResult(
        final_validation_result=validation,
        processed_dataframe=processed,
        valid_dataframe=valid,
        invalid_dataframe=invalid,
        processing_status="completed",
    )


def test_build_result_overview_returns_expected_counts():
    overview = build_result_overview(make_result())

    assert overview == {
        "processing_status": "completed",
        "processed_records": 3,
        "valid_records": 2,
        "invalid_records": 1,
        "validation_errors": 1,
    }


def test_build_result_datasets_returns_original_frames_without_mutation():
    result = make_result()

    original = result.processed_dataframe.copy(deep=True)

    datasets = build_result_datasets(result)

    assert set(datasets) == {
        "processed",
        "valid",
        "invalid",
    }

    assert datasets["processed"].equals(original)
    assert result.processed_dataframe.equals(original)


def test_build_validation_errors_dataframe_has_stable_columns_and_details():
    errors = build_validation_errors_dataframe(
        make_result()
    )

    assert list(errors.columns) == [
        "row_position",
        "row_index",
        "column",
        "rule",
        "message",
        "value",
    ]

    assert len(errors) == 1
    assert errors.loc[0, "column"] == "email"

    assert (
        errors.loc[0, "message"]
        == "Invalid email address."
    )


def test_build_validation_errors_dataframe_handles_no_errors():
    result = make_result()

    result.final_validation_result.errors = []

    errors = build_validation_errors_dataframe(result)

    assert errors.empty
    assert "message" in errors.columns


def test_helpers_reject_invalid_result_type():
    with pytest.raises(
        TypeError,
        match="ProcessingResult",
    ):
        build_result_overview({})


def test_build_result_datasets_rejects_missing_dataframe():
    result = make_result()

    result.invalid_dataframe = None

    with pytest.raises(
        ValueError,
        match="invalid DataFrame",
    ):
        build_result_datasets(result)
