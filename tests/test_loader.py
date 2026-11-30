"""Unit tests for the dataset loader."""

from io import BytesIO

import pandas as pd
import pytest

from src.data_import.loader import load_dataset
from src.utils.exceptions import FileImportError


def test_load_valid_csv() -> None:
    """Loader must successfully read CSV content."""

    content = (
        b"customer_id,name\n"
        b"C001,Andi\n"
        b"C002,Budi\n"
    )

    dataframe, metadata = load_dataset(
        source=content,
        filename="customers.csv",
    )

    assert len(dataframe) == 2

    assert list(dataframe.columns) == [
        "customer_id",
        "name",
    ]

    assert metadata.filename == "customers.csv"

    assert metadata.file_format == "csv"

    assert metadata.rows == 2

    assert metadata.columns == 2


def test_load_csv_from_file_object() -> None:
    """Loader must support binary file-like objects."""

    content = BytesIO(
        b"id,name\n1,Andi\n2,Budi\n"
    )

    content.name = "customers.csv"

    dataframe, metadata = load_dataset(content)

    assert len(dataframe) == 2

    assert metadata.filename == "customers.csv"


def test_load_valid_excel() -> None:
    """Loader must successfully read XLSX content."""

    buffer = BytesIO()

    source_dataframe = pd.DataFrame(
        {
            "id": [1, 2],
            "name": ["Andi", "Budi"],
        }
    )

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl",
    ) as writer:
        source_dataframe.to_excel(
            writer,
            index=False,
        )

    dataframe, metadata = load_dataset(
        source=buffer.getvalue(),
        filename="customers.xlsx",
    )

    assert len(dataframe) == 2

    assert metadata.file_format == "xlsx"

    assert metadata.rows == 2


def test_reject_empty_file() -> None:
    """Loader must reject zero-byte files."""

    with pytest.raises(FileImportError):
        load_dataset(
            source=b"",
            filename="empty.csv",
        )


def test_reject_unsupported_format() -> None:
    """Loader must reject unsupported extensions."""

    with pytest.raises(FileImportError):
        load_dataset(
            source=b"some content",
            filename="dataset.txt",
        )


def test_reject_missing_file() -> None:
    """Loader must reject nonexistent file paths."""

    with pytest.raises(FileImportError):
        load_dataset(
            source="nonexistent_dataset.csv",
        )


def test_reject_csv_without_columns() -> None:
    """Loader must reject CSV files without readable headers."""

    with pytest.raises(FileImportError):
        load_dataset(
            source=b"",
            filename="no_header.csv",
        )


def test_header_only_csv() -> None:
    """Loader must support datasets with headers but no records."""

    dataframe, metadata = load_dataset(
        source=b"id,name\n",
        filename="empty_dataset.csv",
    )

    assert dataframe.empty

    assert list(dataframe.columns) == ["id", "name"]

    assert metadata.rows == 0

    assert metadata.columns == 2


def test_original_csv_content_is_preserved() -> None:
    """Loading must not modify source bytes."""

    content = b"id,name\n1,Andi\n"

    original = content[:]

    load_dataset(
        source=content,
        filename="customers.csv",
    )

    assert content == original
