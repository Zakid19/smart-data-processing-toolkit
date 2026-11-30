"""Public interface for the data processing engine."""

import pandas as pd

from src.core.models import ProcessingConfig, ProcessingResult
from src.core.pipeline import process_dataset
from src.export.exporter import export_dataset
from src.profiling.profiler import profile_dataset


class DataProcessor:
    """Facade for Smart Data Processing Toolkit."""

    def profile(
        self,
        dataframe: pd.DataFrame,
    ) -> dict:
        """Generate a dataset profile."""

        return profile_dataset(dataframe)

    def process(
        self,
        dataframe: pd.DataFrame,
        config: ProcessingConfig | None = None,
    ) -> ProcessingResult:
        """Execute the complete processing workflow."""

        return process_dataset(
            dataframe=dataframe,
            config=config,
        )

    def export(
        self,
        dataframe: pd.DataFrame,
        file_format: str = "csv",
    ) -> bytes:
        """Export a DataFrame into downloadable bytes."""

        return export_dataset(
            dataframe=dataframe,
            file_format=file_format,
        )
