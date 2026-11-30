"""End-to-end dataset processing pipeline."""

import pandas as pd

from src.cleaning.cleaner import clean_dataset
from src.core.models import ProcessingConfig, ProcessingResult
from src.profiling.profiler import profile_dataset
from src.reporting.report_generator import generate_quality_report
from src.transformation.transformer import transform_dataset
from src.utils.exceptions import ProcessingError
from src.utils.logger import logger
from src.validation.validator import validate_dataset


def process_dataset(
    dataframe: pd.DataFrame,
    config: ProcessingConfig | None = None,
) -> ProcessingResult:
    """
    Execute the complete dataset processing workflow.

    Workflow:
    1. Initial profiling
    2. Data cleaning
    3. Initial validation
    4. Data transformation
    5. Final validation
    6. Final profiling
    7. Quality reporting

    Invalid records are not discarded during initial validation.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise ProcessingError(
            "Input must be a Pandas DataFrame."
        )

    config = config or ProcessingConfig()

    try:
        logger.info(
            "Starting dataset processing pipeline."
        )

        original_profile = profile_dataset(
            dataframe
        )

        cleaned_dataframe, cleaning_summary = clean_dataset(
            dataframe,
            config.cleaning,
        )

        initial_validation = validate_dataset(
            cleaned_dataframe,
            config.validation,
        )

        transformed_dataframe, transformation_summary = (
            transform_dataset(
                cleaned_dataframe,
                config.transformation,
            )
        )

        final_validation = validate_dataset(
            transformed_dataframe,
            config.validation,
        )

        final_profile = profile_dataset(
            transformed_dataframe
        )

        quality_report = generate_quality_report(
            original_profile=original_profile,
            final_profile=final_profile,
            cleaning_summary=cleaning_summary,
            initial_validation=initial_validation,
            final_validation=final_validation,
            transformation_summary=transformation_summary,
            processing_status="completed",
        )

        result = ProcessingResult(
            original_profile=original_profile,
            cleaning_summary=cleaning_summary,
            initial_validation_result=initial_validation,
            transformation_summary=transformation_summary,
            final_validation_result=final_validation,
            final_profile=final_profile,
            processed_dataframe=transformed_dataframe,
            valid_dataframe=final_validation.valid_dataframe,
            invalid_dataframe=final_validation.invalid_dataframe,
            quality_report=quality_report,
            processing_status="completed",
        )

        logger.info(
            "Dataset processing completed successfully."
        )

        return result

    except Exception as exc:
        logger.exception(
            "Dataset processing pipeline failed."
        )

        raise ProcessingError(
            "Dataset processing failed.",
            details=str(exc),
        ) from exc
