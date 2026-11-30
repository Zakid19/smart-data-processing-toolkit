"""Dataset loading and import utilities."""

import io
from pathlib import Path
from typing import Any, BinaryIO

import pandas as pd

from config.settings import settings
from src.core.models import DatasetMetadata
from src.utils.exceptions import FileImportError
from src.utils.logger import logger


SUPPORTED_ENCODINGS = (
    "utf-8-sig",
    "utf-8",
    "cp1252",
    "latin-1",
)


def _get_file_content(
    source: str | Path | bytes | BinaryIO | Any,
    filename: str | None,
) -> tuple[bytes, str]:
    """Read file content and determine its filename."""

    try:
        if isinstance(source, bytes):
            content = source
            resolved_name = filename or "uploaded_dataset"

        elif isinstance(source, (str, Path)):
            path = Path(source)

            if not path.exists():
                raise FileImportError(
                    f"File not found: {path}"
                )

            if not path.is_file():
                raise FileImportError(
                    f"Path is not a file: {path}"
                )

            content = path.read_bytes()

            resolved_name = filename or path.name

        elif hasattr(source, "getvalue"):
            content = source.getvalue()

            resolved_name = (
                filename
                or getattr(source, "name", "uploaded_dataset")
            )

        elif hasattr(source, "read"):
            current_position = None

            if hasattr(source, "tell"):
                current_position = source.tell()

            content = source.read()

            if current_position is not None and hasattr(source, "seek"):
                source.seek(current_position)

            resolved_name = (
                filename
                or getattr(source, "name", "uploaded_dataset")
            )

        else:
            raise FileImportError(
                "Unsupported file source."
            )

        if not isinstance(content, bytes):
            raise FileImportError(
                "File content must be binary data."
            )

        return content, Path(resolved_name).name

    except FileImportError:
        raise

    except OSError as exc:
        raise FileImportError(
            "Unable to read the uploaded file.",
            details=str(exc),
        ) from exc


def _read_csv(
    content: bytes,
    encoding: str | None = None,
    delimiter: str | None = None,
) -> pd.DataFrame:
    """Read CSV content with controlled encoding fallback."""

    encodings = (
        (encoding,)
        if encoding is not None
        else SUPPORTED_ENCODINGS
    )

    last_error: Exception | None = None

    for current_encoding in encodings:
        try:
            return pd.read_csv(
                io.BytesIO(content),
                encoding=current_encoding,
                sep=delimiter or ",",
            )

        except UnicodeDecodeError as exc:
            last_error = exc

        except pd.errors.EmptyDataError as exc:
            raise FileImportError(
                "The CSV file does not contain a readable header."
            ) from exc

        except pd.errors.ParserError as exc:
            raise FileImportError(
                "The CSV structure is invalid or inconsistent.",
                details=str(exc),
            ) from exc

        except (LookupError, ValueError, OSError) as exc:
            raise FileImportError(
                "Unable to parse the CSV file.",
                details=str(exc),
            ) from exc

    raise FileImportError(
        "Unable to decode the CSV file using supported encodings.",
        details=str(last_error),
    )


def _read_excel(
    content: bytes,
    sheet_name: str | int,
) -> pd.DataFrame:
    """Read XLSX content."""

    try:
        return pd.read_excel(
            io.BytesIO(content),
            sheet_name=sheet_name,
            engine="openpyxl",
        )

    except ImportError as exc:
        raise FileImportError(
            "Excel processing dependency is unavailable.",
            details=str(exc),
        ) from exc

    except ValueError as exc:
        raise FileImportError(
            "The requested worksheet could not be read.",
            details=str(exc),
        ) from exc

    except Exception as exc:
        raise FileImportError(
            "Unable to read the Excel file.",
            details=str(exc),
        ) from exc


def load_dataset(
    source: str | Path | bytes | BinaryIO | Any,
    filename: str | None = None,
    sheet_name: str | int = 0,
    encoding: str | None = None,
    delimiter: str | None = None,
) -> tuple[pd.DataFrame, DatasetMetadata]:
    """
    Load a CSV or XLSX dataset.

    Parameters
    ----------
    source:
        File path, bytes, or binary file-like object.

    filename:
        Optional original filename.

    sheet_name:
        Excel worksheet name or index. Defaults to first sheet.

    encoding:
        Optional explicit CSV encoding.

    delimiter:
        Optional CSV delimiter. Defaults to comma.

    Returns
    -------
    tuple[pd.DataFrame, DatasetMetadata]
        Loaded dataset and its metadata.
    """

    content, resolved_name = _get_file_content(
        source=source,
        filename=filename,
    )

    if not content:
        raise FileImportError(
            "The uploaded file is empty."
        )

    extension = Path(resolved_name).suffix.lower().lstrip(".")

    if extension not in settings.supported_extensions:
        raise FileImportError(
            f"Unsupported file format: .{extension}"
        )

    file_size = len(content)

    if file_size > settings.get_max_upload_size_bytes():
        raise FileImportError(
            f"File exceeds the maximum upload size "
            f"of {settings.max_upload_size_mb} MB."
        )

    logger.info(
        "Starting dataset import: %s",
        resolved_name,
    )

    if extension == "csv":
        dataframe = _read_csv(
            content=content,
            encoding=encoding,
            delimiter=delimiter,
        )

        resolved_sheet_name = None

    else:
        dataframe = _read_excel(
            content=content,
            sheet_name=sheet_name,
        )

        resolved_sheet_name = str(sheet_name)

    if len(dataframe.columns) == 0:
        raise FileImportError(
            "The dataset does not contain any columns."
        )

    metadata = DatasetMetadata(
        filename=resolved_name,
        file_format=extension,
        rows=len(dataframe),
        columns=len(dataframe.columns),
        size_bytes=file_size,
        sheet_name=resolved_sheet_name,
    )

    logger.info(
        "Dataset imported successfully: %s rows, %s columns.",
        metadata.rows,
        metadata.columns,
    )

    return dataframe, metadata
