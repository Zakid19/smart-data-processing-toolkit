"""Dataset export utilities."""

from io import BytesIO

import pandas as pd

from src.utils.exceptions import ExportError
from src.utils.logger import logger


SUPPORTED_EXPORT_FORMATS = {
    "csv",
    "xlsx",
}


def export_dataset(
    dataframe: pd.DataFrame,
    file_format: str = "csv",
) -> bytes:
    """
    Export a DataFrame into CSV or XLSX bytes.

    The original DataFrame is never modified.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise ExportError(
            "Input must be a Pandas DataFrame."
        )

    normalized_format = file_format.lower().lstrip(".")

    if normalized_format not in SUPPORTED_EXPORT_FORMATS:
        raise ExportError(
            f"Unsupported export format: {file_format}"
        )

    try:
        buffer = BytesIO()

        if normalized_format == "csv":
            content = dataframe.to_csv(
                index=False,
                encoding="utf-8",
            )

            result = content.encode("utf-8")

        else:
            with pd.ExcelWriter(
                buffer,
                engine="openpyxl",
            ) as writer:
                dataframe.to_excel(
                    writer,
                    index=False,
                    sheet_name="Processed Data",
                )

            result = buffer.getvalue()

        logger.info(
            "Dataset exported successfully: %s format, %s rows.",
            normalized_format,
            len(dataframe),
        )

        return result

    except Exception as exc:
        logger.exception(
            "Dataset export failed."
        )

        raise ExportError(
            "Unable to export the dataset.",
            details=str(exc),
        ) from exc
