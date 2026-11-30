"""Edge-case and error-handling tests for import, processing, and export."""

from io import BytesIO

import pandas as pd
import pytest

from src.application import DatasetApplicationService
from src.core.models import (
    CleaningConfig,
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)
from src.core.pipeline import process_dataset
from src.data_import.loader import load_dataset
from src.export.exporter import export_dataset
from src.utils.exceptions import (
    ExportError,
    FileImportError,
    ProcessingError,
)


@pytest.mark.parametrize(
    "dataframe",
    [
        pd.DataFrame(columns=["id", "name"]),
        pd.DataFrame(
            {
                "id": pd.Series(dtype="int64"),
                "name": pd.Series(dtype="object"),
            }
        ),
    ],
)
def test_pipeline_processes_empty_dataset_without_losing_schema(
    dataframe: pd.DataFrame,
) -> None:
    original = dataframe.copy(deep=True)

    result = process_dataset(dataframe)

    assert result.processing_status == "completed"
    assert result.processed_dataframe.empty
    assert result.valid_dataframe.empty
    assert result.invalid_dataframe.empty
    assert list(result.processed_dataframe.columns) == list(dataframe.columns)
    pd.testing.assert_frame_equal(dataframe, original)


def test_pipeline_handles_dataframe_with_rows_but_no_columns() -> None:
    dataframe = pd.DataFrame(index=range(3))

    result = process_dataset(dataframe)

    assert result.processed_dataframe.shape == (3, 0)
    assert result.valid_dataframe.shape == (3, 0)
    assert result.invalid_dataframe.empty


def test_csv_import_supports_utf8_bom_without_creating_bom_in_column_name() -> None:
    content = "\ufeffid,name\n1,Alice\n".encode("utf-8")

    dataframe, metadata = load_dataset(
        content,
        filename="bom.csv",
    )

    assert list(dataframe.columns) == ["id", "name"]
    assert dataframe.iloc[0].to_dict() == {"id": 1, "name": "Alice"}
    assert metadata.rows == 1


def test_csv_import_uses_supported_encoding_fallback() -> None:
    content = "id,name\n1,André\n".encode("cp1252")

    dataframe, _ = load_dataset(
        content,
        filename="legacy.csv",
    )

    assert dataframe.loc[0, "name"] == "André"


def test_csv_import_rejects_unreadable_explicit_encoding() -> None:
    content = b"id,name\n1,Alice\n"

    with pytest.raises(FileImportError) as error:
        load_dataset(
            content,
            filename="data.csv",
            encoding="not-a-real-encoding",
        )

    assert error.value.message == "Unable to parse the CSV file."


def test_csv_import_rejects_malformed_csv_structure() -> None:
    content = b'id,name\n1,"Alice\n2,Bob\n'

    with pytest.raises(FileImportError) as error:
        load_dataset(content, filename="malformed.csv")

    assert error.value.message == (
        "The CSV structure is invalid or inconsistent."
    )


def test_excel_import_rejects_corrupted_workbook() -> None:
    with pytest.raises(FileImportError) as error:
        load_dataset(
            b"this is not an xlsx workbook",
            filename="corrupted.xlsx",
        )

    assert error.value.message == "Unable to read the Excel file."
    assert error.value.details


def test_excel_import_rejects_missing_worksheet() -> None:
    source = BytesIO()
    with pd.ExcelWriter(source, engine="openpyxl") as writer:
        pd.DataFrame({"id": [1]}).to_excel(
            writer,
            index=False,
            sheet_name="Customers",
        )

    with pytest.raises(FileImportError) as error:
        load_dataset(
            source.getvalue(),
            filename="customers.xlsx",
            sheet_name="Orders",
        )

    assert error.value.message == "The requested worksheet could not be read."


def test_pipeline_normalizes_colliding_column_names_uniquely() -> None:
    dataframe = pd.DataFrame(
        {
            "Customer Name": ["Alice"],
            "customer-name": ["Bob"],
            "customer_name": ["Carol"],
        }
    )

    result = process_dataset(
        dataframe,
        ProcessingConfig(
            cleaning=CleaningConfig(normalize_column_names=True),
        ),
    )

    assert list(result.processed_dataframe.columns) == [
        "customer_name",
        "customer_name_2",
        "customer_name_3",
    ]
    assert result.processed_dataframe.iloc[0].tolist() == [
        "Alice",
        "Bob",
        "Carol",
    ]


def test_pipeline_rejects_transformation_reference_after_column_was_removed() -> None:
    dataframe = pd.DataFrame(
        {
            "id": [1],
            "temporary": ["remove me"],
        }
    )
    original = dataframe.copy(deep=True)

    with pytest.raises(ProcessingError, match="Dataset processing failed"):
        process_dataset(
            dataframe,
            ProcessingConfig(
                cleaning=CleaningConfig(
                    missing_value_strategies={"temporary": "drop_column"},
                ),
                transformation=TransformationConfig(
                    numeric_rounding={"temporary": 0},
                ),
            ),
        )

    pd.testing.assert_frame_equal(dataframe, original)


def test_pipeline_rejects_unknown_validation_column_without_mutating_input() -> None:
    dataframe = pd.DataFrame({"id": [1, 2]})
    original = dataframe.copy(deep=True)

    with pytest.raises(ProcessingError, match="Dataset processing failed"):
        process_dataset(
            dataframe,
            ProcessingConfig(
                validation=ValidationConfig(
                    not_null_columns=["missing_column"],
                ),
            ),
        )

    pd.testing.assert_frame_equal(dataframe, original)


def test_application_service_does_not_mutate_source_during_failed_processing() -> None:
    service = DatasetApplicationService()
    dataframe = pd.DataFrame({"amount": ["10", "invalid"]})
    original = dataframe.copy(deep=True)

    with pytest.raises(ProcessingError):
        service.process_dataset(
            dataframe,
            ProcessingConfig(
                transformation=TransformationConfig(
                    numeric_rounding={"unknown_column": 2},
                ),
            ),
        )

    pd.testing.assert_frame_equal(dataframe, original)


def test_export_wraps_excel_writer_failure_as_export_error(monkeypatch) -> None:
    dataframe = pd.DataFrame({"id": [1]})

    def fail_excel_writer(*args, **kwargs):
        raise OSError("simulated storage failure")

    monkeypatch.setattr(pd, "ExcelWriter", fail_excel_writer)

    with pytest.raises(ExportError) as error:
        export_dataset(dataframe, "xlsx")

    assert error.value.message == "Unable to export the dataset."
    assert error.value.details == "simulated storage failure"
    assert isinstance(error.value.__cause__, OSError)


def test_export_rejects_non_dataframe_input() -> None:
    with pytest.raises(ExportError, match="Input must be a Pandas DataFrame"):
        export_dataset([{"id": 1}], "csv")
