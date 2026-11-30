"""Unit tests for dataset export."""

from io import BytesIO

import pandas as pd
import pytest

from src.export.exporter import export_dataset
from src.utils.exceptions import ExportError


def test_export_csv() -> None:
    dataframe = pd.DataFrame(
        {
            "id": [1, 2],
            "name": ["Andi", "Budi"],
        }
    )

    content = export_dataset(
        dataframe,
        "csv",
    )

    assert isinstance(content, bytes)

    assert b"id,name" in content

    assert b"Andi" in content


def test_export_excel() -> None:
    dataframe = pd.DataFrame(
        {
            "id": [1, 2],
            "name": ["Andi", "Budi"],
        }
    )

    content = export_dataset(
        dataframe,
        "xlsx",
    )

    assert isinstance(content, bytes)

    restored = pd.read_excel(
        BytesIO(content),
        engine="openpyxl",
    )

    pd.testing.assert_frame_equal(
        restored,
        dataframe,
    )


def test_reject_unsupported_export_format() -> None:
    dataframe = pd.DataFrame(
        {"id": [1]}
    )

    with pytest.raises(ExportError):
        export_dataset(
            dataframe,
            "json",
        )


def test_export_empty_dataframe() -> None:
    dataframe = pd.DataFrame(
        columns=["id", "name"]
    )

    content = export_dataset(
        dataframe,
        "csv",
    )

    assert b"id,name" in content


def test_export_preserves_original_dataframe() -> None:
    dataframe = pd.DataFrame(
        {
            "id": [1, 2],
        }
    )

    original = dataframe.copy(deep=True)

    export_dataset(dataframe, "csv")

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )
