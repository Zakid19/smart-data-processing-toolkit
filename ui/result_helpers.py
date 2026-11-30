"""Pure helpers for processing result presentation and export."""

import pandas as pd

from src.core.models import ProcessingResult


def build_validation_errors_dataframe(result: ProcessingResult) -> pd.DataFrame:
    """Return final validation issues as a tabular DataFrame."""

    if not isinstance(result, ProcessingResult):
        raise TypeError("result must be a ProcessingResult instance.")

    validation = result.final_validation_result
    errors = validation.errors if validation is not None else []

    columns = [
        "row_position",
        "row_index",
        "column",
        "rule",
        "message",
        "value",
    ]

    return pd.DataFrame(errors, columns=columns)


def build_result_datasets(result: ProcessingResult) -> dict[str, pd.DataFrame]:
    """Return the exportable processing datasets without modifying them."""

    if not isinstance(result, ProcessingResult):
        raise TypeError("result must be a ProcessingResult instance.")

    datasets = {
        "processed": result.processed_dataframe,
        "valid": result.valid_dataframe,
        "invalid": result.invalid_dataframe,
    }

    for name, dataframe in datasets.items():
        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError(
                f"Processing result has no valid {name} DataFrame."
            )

    return datasets


def build_result_overview(result: ProcessingResult) -> dict[str, int | str]:
    """Build simple result metrics for display and tests."""

    datasets = build_result_datasets(result)

    validation_summary = (
        result.final_validation_result.summary
        if result.final_validation_result is not None
        else {}
    )

    return {
        "processing_status": result.processing_status,
        "processed_records": len(datasets["processed"]),
        "valid_records": len(datasets["valid"]),
        "invalid_records": len(datasets["invalid"]),
        "validation_errors": int(
            validation_summary.get("total_errors", 0)
        ),
    }
