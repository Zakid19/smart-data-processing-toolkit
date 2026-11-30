"""Tests for application-level processing orchestration."""

import pandas as pd
import pytest

from src.application import ProcessingApplicationService
from src.core.models import (
    ProcessingConfig,
    ProcessingResult,
    ValidationResult,
)
from src.core.processor import DataProcessor
from src.utils.exceptions import ProcessingError


class RecordingProcessor:
    """Processor test double with controllable output."""

    def __init__(self, result=None, mutate_input=False):
        self.result = result
        self.mutate_input = mutate_input
        self.received_dataframe = None
        self.received_config = None

    def process(self, dataframe, config=None):
        self.received_dataframe = dataframe
        self.received_config = config

        if self.mutate_input:
            dataframe.loc[
                dataframe.index[0],
                dataframe.columns[0],
            ] = "changed"

        return self.result


def make_result(dataframe=None):
    processed = dataframe if dataframe is not None else pd.DataFrame(
        {"name": ["Alice", "Bob"]}
    )

    valid = processed.iloc[[0]].copy()
    invalid = processed.iloc[[1]].copy()

    final_validation = ValidationResult(
        valid_dataframe=valid,
        invalid_dataframe=invalid,
        errors=[
            {
                "row_position": 1,
                "row_index": 1,
                "column": "name",
                "rule": "example",
                "message": "Example validation issue.",
                "value": "Bob",
            }
        ],
        summary={
            "total_records": 2,
            "valid_records": 1,
            "invalid_records": 1,
            "total_errors": 1,
        },
    )

    return ProcessingResult(
        initial_validation_result=final_validation,
        final_validation_result=final_validation,
        processed_dataframe=processed.copy(deep=True),
        valid_dataframe=valid,
        invalid_dataframe=invalid,
        quality_report={"processing_status": "completed"},
        processing_status="completed",
    )


def test_execute_delegates_config_and_passes_independent_copy():
    dataframe = pd.DataFrame({"name": ["Alice", "Bob"]})
    original = dataframe.copy(deep=True)
    config = ProcessingConfig()

    processor = RecordingProcessor(
        result=make_result(dataframe)
    )

    service = ProcessingApplicationService(
        processor=processor
    )

    result = service.execute(dataframe, config)

    assert isinstance(result, ProcessingResult)
    assert processor.received_config is config
    assert processor.received_dataframe is not dataframe

    pd.testing.assert_frame_equal(
        processor.received_dataframe,
        original,
    )

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )


def test_execute_rejects_non_dataframe_input():
    service = ProcessingApplicationService()

    with pytest.raises(
        ProcessingError,
        match="Pandas DataFrame",
    ):
        service.execute(["not", "a", "dataframe"])


def test_execute_rejects_invalid_processing_config():
    service = ProcessingApplicationService()

    with pytest.raises(
        ProcessingError,
        match="ProcessingConfig",
    ):
        service.execute(
            pd.DataFrame({"id": [1]}),
            {},
        )


def test_execute_rejects_engine_result_with_wrong_type():
    processor = RecordingProcessor(
        result={"status": "completed"}
    )

    service = ProcessingApplicationService(
        processor=processor
    )

    with pytest.raises(
        ProcessingError,
        match="invalid result type",
    ):
        service.execute(pd.DataFrame({"id": [1]}))


def test_execute_rejects_incomplete_processing_result():
    result = ProcessingResult(
        processing_status="completed"
    )

    processor = RecordingProcessor(result=result)

    service = ProcessingApplicationService(
        processor=processor
    )

    with pytest.raises(
        ProcessingError,
        match="invalid processed_dataframe",
    ):
        service.execute(pd.DataFrame({"id": [1]}))


def test_execute_rejects_missing_final_validation_result():
    dataframe = pd.DataFrame({"id": [1, 2]})
    result = make_result(dataframe)
    result.final_validation_result = None

    service = ProcessingApplicationService(
        processor=RecordingProcessor(result=result)
    )

    with pytest.raises(
        ProcessingError,
        match="final validation",
    ):
        service.execute(dataframe)


def test_execute_rejects_inconsistent_valid_invalid_partition():
    dataframe = pd.DataFrame({"id": [1, 2]})
    result = make_result(dataframe)

    empty_invalid = dataframe.iloc[0:0].copy()

    result.invalid_dataframe = empty_invalid
    result.final_validation_result.invalid_dataframe = (
        empty_invalid.copy()
    )

    service = ProcessingApplicationService(
        processor=RecordingProcessor(result=result)
    )

    with pytest.raises(
        ProcessingError,
        match="counts are inconsistent",
    ):
        service.execute(dataframe)


def test_execute_rejects_validation_output_mismatch():
    dataframe = pd.DataFrame({"id": [1, 2]})
    result = make_result(dataframe)

    result.valid_dataframe = dataframe.iloc[[1]].copy()

    service = ProcessingApplicationService(
        processor=RecordingProcessor(result=result)
    )

    with pytest.raises(
        ProcessingError,
        match="Valid records do not match",
    ):
        service.execute(dataframe)


def test_execute_rejects_incomplete_quality_report():
    dataframe = pd.DataFrame({"id": [1, 2]})
    result = make_result(dataframe)

    result.quality_report = None

    service = ProcessingApplicationService(
        processor=RecordingProcessor(result=result)
    )

    with pytest.raises(
        ProcessingError,
        match="quality report",
    ):
        service.execute(dataframe)


def test_execute_rejects_processor_mutating_only_its_working_copy():
    dataframe = pd.DataFrame(
        {"name": ["Alice", "Bob"]}
    )

    original = dataframe.copy(deep=True)
    result = make_result(dataframe)

    processor = RecordingProcessor(
        result=result,
        mutate_input=True,
    )

    service = ProcessingApplicationService(
        processor=processor
    )

    service.execute(dataframe)

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )

    assert processor.received_dataframe is not dataframe


def test_execute_integrates_with_real_processing_engine():
    service = ProcessingApplicationService(
        processor=DataProcessor()
    )

    dataframe = pd.DataFrame(
        {
            "age": ["23", "invalid", "30"],
        }
    )

    original = dataframe.copy(deep=True)
    config = ProcessingConfig()

    result = service.execute(dataframe, config)

    assert result.processing_status == "completed"
    assert len(result.processed_dataframe) == 3

    assert (
        len(result.valid_dataframe)
        + len(result.invalid_dataframe)
        == 3
    )

    assert (
        result.initial_validation_result.summary["total_records"]
        == 3
    )

    assert result.quality_report["processing_status"] == "completed"

    pd.testing.assert_frame_equal(
        dataframe,
        original,
    )
