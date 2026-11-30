"""Data quality report generation."""

from typing import Any

from src.core.models import (
    CleaningSummary,
    TransformationSummary,
    ValidationResult,
)
from src.utils.exceptions import ProcessingError
from src.utils.logger import logger


def generate_quality_report(
    original_profile: dict[str, Any],
    final_profile: dict[str, Any],
    cleaning_summary: CleaningSummary | None = None,
    initial_validation: ValidationResult | None = None,
    final_validation: ValidationResult | None = None,
    transformation_summary: TransformationSummary | None = None,
    processing_status: str = "completed",
) -> dict[str, Any]:
    """
    Generate a structured before-and-after quality report.
    """

    try:
        original = original_profile.get(
            "dataset_summary",
            {},
        )

        final = final_profile.get(
            "dataset_summary",
            {},
        )

        rows_before = original.get(
            "total_rows",
            0,
        )

        rows_after = final.get(
            "total_rows",
            0,
        )

        missing_before = original.get(
            "total_missing_values",
            0,
        )

        missing_after = final.get(
            "total_missing_values",
            0,
        )

        duplicates_before = original.get(
            "duplicate_rows",
            0,
        )

        duplicates_after = final.get(
            "duplicate_rows",
            0,
        )

        final_validation_summary = (
            final_validation.summary
            if final_validation is not None
            else {}
        )

        initial_validation_summary = (
            initial_validation.summary
            if initial_validation is not None
            else {}
        )

        report = {
            "processing_status": processing_status,

            "dataset_before": {
                "rows": rows_before,
                "columns": original.get(
                    "total_columns",
                    0,
                ),
                "missing_values": missing_before,
                "duplicate_rows": duplicates_before,
            },

            "dataset_after": {
                "rows": rows_after,
                "columns": final.get(
                    "total_columns",
                    0,
                ),
                "missing_values": missing_after,
                "duplicate_rows": duplicates_after,
            },

            "data_changes": {
                "rows_change": rows_after - rows_before,
                "columns_change": (
                    final.get("total_columns", 0)
                    - original.get("total_columns", 0)
                ),
                "missing_values_change": (
                    missing_after - missing_before
                ),
                "missing_values_reduced": max(
                    missing_before - missing_after,
                    0,
                ),
                "duplicate_rows_change": (
                    duplicates_after - duplicates_before
                ),
                "duplicate_rows_reduced": max(
                    duplicates_before - duplicates_after,
                    0,
                ),
            },

            "cleaning_summary": (
                vars(cleaning_summary)
                if cleaning_summary is not None
                else {}
            ),

            "initial_validation": initial_validation_summary,

            "final_validation": final_validation_summary,

            "transformation_summary": (
                vars(transformation_summary)
                if transformation_summary is not None
                else {}
            ),

            "quality_statistics": {
                "missing_percentage_before": original.get(
                    "missing_percentage",
                    0,
                ),
                "missing_percentage_after": final.get(
                    "missing_percentage",
                    0,
                ),
                "duplicate_percentage_before": original.get(
                    "duplicate_percentage",
                    0,
                ),
                "duplicate_percentage_after": final.get(
                    "duplicate_percentage",
                    0,
                ),
                "valid_records": final_validation_summary.get(
                    "valid_records",
                    0,
                ),
                "invalid_records": final_validation_summary.get(
                    "invalid_records",
                    0,
                ),
                "validation_errors": final_validation_summary.get(
                    "total_errors",
                    0,
                ),
            },
        }

        logger.info(
            "Quality report generated successfully."
        )

        return report

    except Exception as exc:
        logger.exception(
            "Quality report generation failed."
        )

        raise ProcessingError(
            "Unable to generate the data quality report.",
            details=str(exc),
        ) from exc
