"""Unit tests for data quality reporting."""

import pandas as pd

from src.core.models import (
    CleaningSummary,
    TransformationSummary,
    ValidationResult,
)
from src.profiling.profiler import profile_dataset
from src.reporting.report_generator import generate_quality_report


def test_generate_quality_report() -> None:
    original = pd.DataFrame(
        {
            "name": ["Andi", None, "Budi"],
        }
    )

    final = pd.DataFrame(
        {
            "name": ["Andi", "Budi"],
        }
    )

    initial_validation = ValidationResult(
        valid_dataframe=original.iloc[[0, 2]],
        invalid_dataframe=original.iloc[[1]],
        errors=[],
        summary={
            "valid_records": 2,
            "invalid_records": 1,
            "total_errors": 1,
        },
    )

    final_validation = ValidationResult(
        valid_dataframe=final,
        invalid_dataframe=final.iloc[0:0],
        errors=[],
        summary={
            "valid_records": 2,
            "invalid_records": 0,
            "total_errors": 0,
        },
    )

    report = generate_quality_report(
        original_profile=profile_dataset(original),
        final_profile=profile_dataset(final),
        cleaning_summary=CleaningSummary(
            rows_before=3,
            rows_after=2,
        ),
        initial_validation=initial_validation,
        final_validation=final_validation,
        transformation_summary=TransformationSummary(
            rows_before=2,
            rows_after=2,
        ),
    )

    assert report["processing_status"] == "completed"

    assert report["dataset_before"]["rows"] == 3

    assert report["dataset_after"]["rows"] == 2

    assert report["data_changes"]["rows_change"] == -1

    assert report["quality_statistics"]["valid_records"] == 2

    assert report["quality_statistics"]["invalid_records"] == 0


def test_generate_report_without_optional_summaries() -> None:
    dataframe = pd.DataFrame(
        {"name": ["Andi"]}
    )

    profile = profile_dataset(dataframe)

    report = generate_quality_report(
        original_profile=profile,
        final_profile=profile,
    )

    assert report["cleaning_summary"] == {}

    assert report["initial_validation"] == {}

    assert report["final_validation"] == {}

    assert report["transformation_summary"] == {}
