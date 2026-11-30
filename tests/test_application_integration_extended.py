
"""Extended integration tests across import, processing, reporting, and export."""

from io import BytesIO

import pandas as pd
import pytest
from openpyxl import load_workbook

from src.application import DatasetApplicationService
from src.core.models import (
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)
from src.utils.exceptions import FileImportError


def test_xlsx_import_process_and_export_round_trip() -> None:
    source_dataframe = pd.DataFrame(
        {
            "Customer Name": ["Alice", "Bob"],
            "Status": ["active", "legacy"],
        }
    )
    source = BytesIO()

    with pd.ExcelWriter(source, engine="openpyxl") as writer:
        source_dataframe.to_excel(
            writer,
            index=False,
            sheet_name="Customers",
        )

    source.seek(0)
    source.name = "customers.xlsx"

    service = DatasetApplicationService()

    dataframe, metadata = service.load_dataset(
        source,
        sheet_name="Customers",
    )

    original = dataframe.copy(deep=True)

    result = service.process_dataset(
        dataframe,
        ProcessingConfig(
            validation=ValidationConfig(
                allowed_values={"status": ["active", "inactive"]},
            ),
            transformation=TransformationConfig(
                category_mappings={"status": {"legacy": "active"}},
            ),
        ),
    )

    exported = service.export_dataset(
        result.processed_dataframe,
        "xlsx",
    )

    restored = pd.read_excel(
        BytesIO(exported),
        engine="openpyxl",
    )

    assert metadata.filename == "customers.xlsx"
    assert metadata.file_format == "xlsx"
    assert metadata.sheet_name == "Customers"
    assert metadata.rows == 2

    assert result.processed_dataframe["status"].tolist() == [
        "active",
        "active",
    ]

    assert result.valid_dataframe.shape[0] == 2
    assert result.invalid_dataframe.empty

    pd.testing.assert_frame_equal(dataframe, original)
    pd.testing.assert_frame_equal(
        restored,
        result.processed_dataframe,
    )


def test_csv_custom_delimiter_and_encoding_survive_utf8_export() -> None:
    content = "id;name\n1;André\n2;Søren\n".encode("cp1252")

    service = DatasetApplicationService()

    dataframe, metadata = service.load_dataset(
        content,
        filename="people.csv",
        encoding="cp1252",
        delimiter=";",
    )

    original = dataframe.copy(deep=True)

    exported = service.export_dataset(dataframe, "csv")

    restored = pd.read_csv(
        BytesIO(exported),
        encoding="utf-8",
    )

    assert metadata.file_format == "csv"
    assert dataframe["name"].tolist() == ["André", "Søren"]

    pd.testing.assert_frame_equal(restored, dataframe)
    pd.testing.assert_frame_equal(dataframe, original)


def test_application_service_rejects_malformed_csv_with_domain_error() -> None:
    service = DatasetApplicationService()

    malformed_csv = b'id,name\n1,"Alice\n2,Bob\n'

    with pytest.raises(FileImportError) as error:
        service.load_dataset(
            malformed_csv,
            filename="malformed.csv",
        )

    assert error.value.message == (
        "The CSV structure is invalid or inconsistent."
    )


def test_application_service_loads_dataset_from_filesystem(tmp_path) -> None:
    source_path = tmp_path / "customers.csv"

    source_path.write_text(
        "id,name\n1,Alice\n2,Bob\n",
        encoding="utf-8",
    )

    service = DatasetApplicationService()

    dataframe, metadata = service.load_dataset(source_path)

    assert metadata.filename == "customers.csv"

    assert dataframe.to_dict(orient="records") == [
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"},
    ]


def test_integrated_quality_report_matches_processed_partitions() -> None:
    service = DatasetApplicationService()

    content = (
        b"Customer Name,Status,Email\n"
        b"Alice,active,alice@example.com\n"
        b"Bob,legacy,bob@example.com\n"
        b"Carol,inactive,bad-email\n"
    )

    dataframe, _ = service.load_dataset(
        content,
        filename="customers.csv",
    )

    result = service.process_dataset(
        dataframe,
        ProcessingConfig(
            validation=ValidationConfig(
                allowed_values={"status": ["active", "inactive"]},
                email_columns=["email"],
            ),
            transformation=TransformationConfig(
                category_mappings={"status": {"legacy": "active"}},
            ),
        ),
    )

    report = result.quality_report

    assert report["dataset_before"]["rows"] == 3
    assert report["dataset_after"]["rows"] == 3

    assert report["quality_statistics"]["valid_records"] == 2
    assert report["quality_statistics"]["invalid_records"] == 1

    assert (
        report["final_validation"]["valid_records"]
        == len(result.valid_dataframe)
    )

    assert (
        report["final_validation"]["invalid_records"]
        == len(result.invalid_dataframe)
    )

    assert len(result.processed_dataframe) == (
        len(result.valid_dataframe)
        + len(result.invalid_dataframe)
    )


def test_empty_invalid_partition_can_be_exported_as_csv_and_xlsx() -> None:
    service = DatasetApplicationService()

    empty_invalid = pd.DataFrame(
        {
            "customer_name": pd.Series(dtype="object"),
            "email": pd.Series(dtype="object"),
        }
    )

    csv_content = service.export_dataset(
        empty_invalid,
        "csv",
    )

    xlsx_content = service.export_dataset(
        empty_invalid,
        "xlsx",
    )

    assert csv_content.decode("utf-8").strip() == (
        "customer_name,email"
    )

    workbook = load_workbook(
        BytesIO(xlsx_content),
        read_only=True,
    )

    try:
        worksheet = workbook["Processed Data"]

        assert list(
            next(worksheet.iter_rows(values_only=True))
        ) == [
            "customer_name",
            "email",
        ]

    finally:
        workbook.close()
