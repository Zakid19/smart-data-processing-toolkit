"""Unit and integration tests for the processing pipeline."""

import pandas as pd
import pytest

from src.core.models import (
    CleaningConfig,
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)
from src.core.pipeline import process_dataset
from src.utils.exceptions import ProcessingError


def test_complete_processing_pipeline() -> None:
    """Pipeline must execute all processing stages."""

    dataframe = pd.DataFrame(
        {
            "Customer Name": [
                " Andi ",
                "Budi",
                "Budi",
            ],
            "age": [
                "23",
                "25",
                "25",
            ],
            "city": [
                "JAKARTA",
                "Bandung",
                "Bandung",
            ],
        }
    )

    config = ProcessingConfig(
        cleaning=CleaningConfig(
            strip_whitespace=True,
            normalize_column_names=True,
            remove_duplicates=True,
        ),
        validation=ValidationConfig(
            required_columns=[
                "customer_name",
                "age",
                "city",
            ],
            not_null_columns=[
                "customer_name",
            ],
            data_types={
                "age": "integer",
            },
        ),
        transformation=TransformationConfig(
            dtype_conversions={
                "age": "int64",
            },
            category_mappings={
                "city": {
                    "JAKARTA": "Jakarta",
                },
            },
        ),
    )

    result = process_dataset(
        dataframe,
        config,
    )

    assert result.processing_status == "completed"

    assert len(result.processed_dataframe) == 2

    assert len(result.valid_dataframe) == 2

    assert result.invalid_dataframe.empty

    assert result.quality_report["processing_status"] == "completed"


def test_initial_validation_does_not_discard_records() -> None:
    """Initially invalid records must remain available for transformation."""

    dataframe = pd.DataFrame(
        {
            "age": ["23", "25", "invalid"],
        }
    )

    config = ProcessingConfig(
        cleaning=CleaningConfig(
            strip_whitespace=False,
            normalize_column_names=False,
        ),
        validation=ValidationConfig(
            data_types={
                "age": "integer",
            }
        ),
        transformation=TransformationConfig(
            dtype_conversions={
                "age": "Int64",
            }
        ),
    )

    result = process_dataset(
        dataframe,
        config,
    )

    assert result.initial_validation_result.summary["invalid_records"] == 1

    assert len(result.processed_dataframe) == 3

    assert len(result.invalid_dataframe) == 1

    assert len(result.valid_dataframe) == 2


def test_pipeline_preserves_original_dataset() -> None:
    dataframe = pd.DataFrame(
        {
            "name": [" Andi ", "Budi"],
            "age": [23, 25],
        }
    )

    original = dataframe.copy(deep=True)

    process_dataset(dataframe)

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_pipeline_rejects_non_dataframe() -> None:
    with pytest.raises(ProcessingError):
        process_dataset(
            {"name": ["Andi"]}
        )


def test_pipeline_returns_quality_report() -> None:
    dataframe = pd.DataFrame(
        {
            "id": [1, 2, 2],
        }
    )

    config = ProcessingConfig(
        cleaning=CleaningConfig(
            strip_whitespace=False,
            normalize_column_names=False,
            remove_duplicates=True,
        )
    )

    result = process_dataset(
        dataframe,
        config,
    )

    report = result.quality_report

    assert report["dataset_before"]["rows"] == 3

    assert report["dataset_after"]["rows"] == 2

    assert report["data_changes"]["rows_change"] == -1
