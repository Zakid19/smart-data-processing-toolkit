"""Application services for dataset-related use cases."""

from pathlib import Path
from typing import Any, BinaryIO, Callable

import pandas as pd

from src.application.processing_service import ProcessingApplicationService
from src.core.models import DatasetMetadata, ProcessingConfig, ProcessingResult
from src.core.processor import DataProcessor
from src.data_import.loader import load_dataset as load_dataset_file
from src.utils.exceptions import ApplicationError, FileImportError
from src.utils.logger import logger


DatasetLoader = Callable[..., tuple[pd.DataFrame, DatasetMetadata]]


class DatasetApplicationService:
    """Coordinate dataset import, profiling, processing, and export.

    Streamlit and session-state management intentionally remain outside
    this class. Processing execution is delegated to the dedicated
    ProcessingApplicationService.
    """

    def __init__(
        self,
        processor: DataProcessor | None = None,
        dataset_loader: DatasetLoader | None = None,
        processing_service: ProcessingApplicationService | None = None,
    ) -> None:
        self._processor = processor if processor is not None else DataProcessor()
        self._dataset_loader = (
            dataset_loader
            if dataset_loader is not None
            else load_dataset_file
        )
        self._processing_service = (
            processing_service
            if processing_service is not None
            else ProcessingApplicationService(self._processor)
        )

    def load_dataset(
        self,
        source: str | Path | bytes | BinaryIO | Any,
        filename: str | None = None,
        sheet_name: str | int = 0,
        encoding: str | None = None,
        delimiter: str | None = None,
    ) -> tuple[pd.DataFrame, DatasetMetadata]:
        """Load a CSV/XLSX dataset using the existing import component."""

        try:
            return self._dataset_loader(
                source=source,
                filename=filename,
                sheet_name=sheet_name,
                encoding=encoding,
                delimiter=delimiter,
            )

        except ApplicationError as exc:
            logger.warning(
                "Dataset import rejected: %s | details: %s",
                exc.message,
                exc.details or "not provided",
            )
            raise

        except Exception as exc:
            logger.exception("Unexpected dataset import failure.")
            raise FileImportError(
                "Unable to load the dataset. Check the file and try again.",
                details=str(exc),
            ) from exc

    def profile_dataset(
        self,
        dataframe: pd.DataFrame,
    ) -> dict[str, Any]:
        """Generate a profile without exposing the source frame to mutation."""

        self._validate_dataframe(dataframe)

        return self._processor.profile(
            dataframe.copy(deep=True)
        )

    def process_dataset(
        self,
        dataframe: pd.DataFrame,
        config: ProcessingConfig | None = None,
    ) -> ProcessingResult:
        """Execute the processing use case through the application service."""

        return self._processing_service.execute(dataframe, config)

    def export_dataset(
        self,
        dataframe: pd.DataFrame,
        file_format: str = "csv",
    ) -> bytes:
        """Export a dataset through the existing processing facade."""

        self._validate_dataframe(dataframe)

        return self._processor.export(
            dataframe.copy(deep=True),
            file_format,
        )

    @staticmethod
    def _validate_dataframe(dataframe: pd.DataFrame) -> None:
        """Validate the common DataFrame input contract."""

        if not isinstance(dataframe, pd.DataFrame):
            raise ApplicationError(
                "Input must be a Pandas DataFrame."
            )
