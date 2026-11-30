"""Application service for coordinating processing pipeline execution."""

import pandas as pd

from src.core.models import ProcessingConfig, ProcessingResult, ValidationResult
from src.core.processor import DataProcessor
from src.utils.exceptions import ApplicationError, ProcessingError
from src.utils.logger import logger


class ProcessingApplicationService:
    """Execute the processing use case and enforce its result contract.

    This service coordinates the application-level processing use case.
    The existing DataProcessor and core pipeline remain responsible for
    profiling, cleaning, validation, transformation, and reporting.
    """

    def __init__(self, processor: DataProcessor | None = None) -> None:
        self._processor = processor if processor is not None else DataProcessor()

    def execute(
        self,
        dataframe: pd.DataFrame,
        config: ProcessingConfig | None = None,
    ) -> ProcessingResult:
        """Execute the pipeline on a working copy and validate its result."""

        self._validate_input(dataframe, config)

        source_snapshot = dataframe.copy(deep=True)
        working_dataframe = dataframe.copy(deep=True)

        try:
            result = self._processor.process(
                working_dataframe,
                config,
            )

            if not dataframe.equals(source_snapshot):
                raise ProcessingError(
                    "The source dataset was modified during processing."
                )

            self._validate_result(result)
            return result

        except ProcessingError as exc:
            # Core pipeline failures are already logged at their source.
            # Application-level contract failures have no chained cause.
            if exc.__cause__ is None:
                logger.error(
                    "Processing application contract failed: %s",
                    exc.message,
                )
            raise

        except ApplicationError:
            raise

        except Exception as exc:
            logger.exception(
                "Unexpected processing application failure."
            )
            raise ProcessingError(
                "Dataset processing failed. Please try again. "
                "If the problem continues, check the application logs.",
                details=str(exc),
            ) from exc

    @staticmethod
    def _validate_input(
        dataframe: pd.DataFrame,
        config: ProcessingConfig | None,
    ) -> None:
        """Validate the application service input contract."""

        if not isinstance(dataframe, pd.DataFrame):
            raise ProcessingError(
                "Input must be a Pandas DataFrame."
            )

        if config is not None and not isinstance(config, ProcessingConfig):
            raise ProcessingError(
                "Processing configuration must be a ProcessingConfig instance."
            )

    @staticmethod
    def _validate_result(result: ProcessingResult) -> None:
        """Validate the structure and consistency of a pipeline result."""

        if not isinstance(result, ProcessingResult):
            raise ProcessingError(
                "The processing engine returned an invalid result type."
            )

        if result.processing_status != "completed":
            raise ProcessingError(
                "The processing pipeline did not complete successfully.",
                details=f"Processing status: {result.processing_status}",
            )

        dataframe_fields = (
            ("processed_dataframe", result.processed_dataframe),
            ("valid_dataframe", result.valid_dataframe),
            ("invalid_dataframe", result.invalid_dataframe),
        )

        for field_name, value in dataframe_fields:
            if not isinstance(value, pd.DataFrame):
                raise ProcessingError(
                    f"Processing result contains an invalid {field_name}."
                )

        if not isinstance(result.initial_validation_result, ValidationResult):
            raise ProcessingError(
                "Processing result is missing valid initial validation output."
            )

        validation_result = result.final_validation_result

        if not isinstance(validation_result, ValidationResult):
            raise ProcessingError(
                "Processing result is missing valid final validation output."
            )

        if not isinstance(validation_result.valid_dataframe, pd.DataFrame):
            raise ProcessingError(
                "Final validation contains an invalid valid_dataframe."
            )

        if not isinstance(validation_result.invalid_dataframe, pd.DataFrame):
            raise ProcessingError(
                "Final validation contains an invalid invalid_dataframe."
            )

        if not result.valid_dataframe.equals(validation_result.valid_dataframe):
            raise ProcessingError(
                "Valid records do not match the final validation output."
            )

        if not result.invalid_dataframe.equals(validation_result.invalid_dataframe):
            raise ProcessingError(
                "Invalid records do not match the final validation output."
            )

        if (
            len(result.valid_dataframe) + len(result.invalid_dataframe)
            != len(result.processed_dataframe)
        ):
            raise ProcessingError(
                "Processed, valid, and invalid record counts are inconsistent."
            )

        if not isinstance(result.quality_report, dict):
            raise ProcessingError(
                "Processing result contains an invalid quality report."
            )
