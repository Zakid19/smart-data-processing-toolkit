"""Tests for the dataset application service."""

from io import BytesIO

import pandas as pd
import pytest

from src.application import DatasetApplicationService
from src.core.models import (
    DatasetMetadata,
    ProcessingConfig,
    ProcessingResult,
    ValidationResult,
)
from src.utils.exceptions import ApplicationError


class RecordingProcessor:
    """Small test double for the DataProcessor facade."""

    def __init__(self):
        self.profile_input = None
        self.process_input = None
        self.process_config = None
        self.export_input = None
        self.export_format = None

    def profile(self, dataframe):
        self.profile_input = dataframe
        return {"profiled_rows": len(dataframe)}

    def process(self, dataframe, config=None):
        self.process_input = dataframe
        self.process_config = config

        valid = dataframe.copy(deep=True)
        invalid = dataframe.iloc[0:0].copy()

        return ProcessingResult(
            initial_validation_result=ValidationResult(
                valid_dataframe=valid,
                invalid_dataframe=invalid,
                summary={"total_records": len(dataframe)},
            ),
            final_validation_result=ValidationResult(
                valid_dataframe=valid,
                invalid_dataframe=invalid,
                summary={"total_records": len(dataframe)},
            ),
            processed_dataframe=dataframe.copy(deep=True),
            valid_dataframe=valid,
            invalid_dataframe=invalid,
            quality_report={"processing_status": "completed"},
            processing_status="completed",
        )

    def export(self, dataframe, file_format="csv"):
        self.export_input = dataframe
        self.export_format = file_format
        return b"exported-data"


def make_dataframe():
    return pd.DataFrame(
        {
            "name": [" Alice ", "Bob"],
            "age": [25, 30],
        }
    )


def test_load_dataset_delegates_to_existing_loader():
    expected_dataframe = make_dataframe()

    expected_metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=2,
        columns=2,
        size_bytes=32,
    )

    calls = {}

    def fake_loader(**kwargs):
        calls.update(kwargs)
        return expected_dataframe, expected_metadata

    service = DatasetApplicationService(
        dataset_loader=fake_loader
    )

    dataframe, metadata = service.load_dataset(
        source=b"name,age\nAlice,25\n",
        filename="customers.csv",
        encoding="utf-8",
        delimiter=",",
    )

    assert dataframe is expected_dataframe
    assert metadata is expected_metadata
    assert calls["filename"] == "customers.csv"
    assert calls["encoding"] == "utf-8"
    assert calls["delimiter"] == ","


def test_profile_dataset_uses_independent_dataframe_copy():
    processor = RecordingProcessor()
    service = DatasetApplicationService(processor=processor)

    dataframe = make_dataframe()
    original = dataframe.copy(deep=True)

    profile = service.profile_dataset(dataframe)

    assert profile == {"profiled_rows": 2}
    assert processor.profile_input is not dataframe

    pd.testing.assert_frame_equal(
        processor.profile_input,
        original,
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_process_dataset_delegates_config_and_uses_independent_copy():
    processor = RecordingProcessor()
    service = DatasetApplicationService(processor=processor)

    dataframe = make_dataframe()
    original = dataframe.copy(deep=True)
    config = ProcessingConfig()

    result = service.process_dataset(dataframe, config)

    assert isinstance(result, ProcessingResult)
    assert result.processing_status == "completed"
    assert processor.process_input is not dataframe
    assert processor.process_config is config

    pd.testing.assert_frame_equal(
        processor.process_input,
        original,
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_export_dataset_delegates_format_and_uses_independent_copy():
    processor = RecordingProcessor()
    service = DatasetApplicationService(processor=processor)

    dataframe = make_dataframe()
    original = dataframe.copy(deep=True)

    content = service.export_dataset(dataframe, "xlsx")

    assert content == b"exported-data"
    assert processor.export_format == "xlsx"
    assert processor.export_input is not dataframe

    pd.testing.assert_frame_equal(
        processor.export_input,
        original,
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


@pytest.mark.parametrize(
    "operation",
    ["profile_dataset", "process_dataset", "export_dataset"],
)
def test_dataframe_use_cases_reject_non_dataframe(operation):
    service = DatasetApplicationService()

    with pytest.raises(
        ApplicationError,
        match="Pandas DataFrame",
    ):
        getattr(service, operation)(
            ["not", "a", "dataframe"]
        )


def test_service_works_with_real_processing_engine():
    service = DatasetApplicationService()

    dataframe = pd.DataFrame(
        {
            "name": [" Alice ", "Bob"],
            "age": ["25", "30"],
        }
    )

    original = dataframe.copy(deep=True)

    profile = service.profile_dataset(dataframe)
    result = service.process_dataset(dataframe)

    exported = service.export_dataset(
        result.processed_dataframe,
        "csv",
    )

    assert profile["dataset_summary"]["total_rows"] == 2
    assert result.processing_status == "completed"
    assert len(result.processed_dataframe) == 2
    assert isinstance(exported, bytes)
    assert exported.startswith(b"name,age")

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_load_dataset_supports_file_like_source():
    service = DatasetApplicationService()

    source = BytesIO(
        b"id,name\n1,Alice\n"
    )

    source.name = "people.csv"

    dataframe, metadata = service.load_dataset(source)

    assert dataframe.to_dict(orient="records") == [
        {"id": 1, "name": "Alice"}
    ]

    assert metadata.filename == "people.csv"
