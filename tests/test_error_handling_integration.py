"""Tests for application-layer error propagation and logging boundaries."""

from unittest.mock import Mock

import pandas as pd
import pytest

from src.application import DatasetApplicationService, ProcessingApplicationService
from src.utils.exceptions import FileImportError, ProcessingError
from src.utils.logger import logger


class FailingProcessor:
    """Processor test double that raises a configured exception."""

    def __init__(self, error):
        self.error = error

    def process(self, dataframe, config=None):
        raise self.error


def test_dataset_import_preserves_application_error_and_user_message(monkeypatch):
    expected = FileImportError(
        "The CSV structure is invalid.",
        details="Parser internals",
    )

    def failing_loader(**kwargs):
        raise expected

    warning = Mock()
    monkeypatch.setattr(logger, "warning", warning)
    service = DatasetApplicationService(dataset_loader=failing_loader)

    with pytest.raises(FileImportError) as error:
        service.load_dataset(b"invalid", filename="broken.csv")

    assert error.value is expected
    assert error.value.message == "The CSV structure is invalid."
    assert "Parser internals" not in error.value.message
    assert warning.call_count == 1
    assert "Dataset import rejected" in warning.call_args.args[0]


def test_unexpected_dataset_import_error_is_wrapped_and_logged(monkeypatch):
    def failing_loader(**kwargs):
        raise RuntimeError("private loader detail")

    exception = Mock()
    monkeypatch.setattr(logger, "exception", exception)
    service = DatasetApplicationService(dataset_loader=failing_loader)

    with pytest.raises(FileImportError) as error:
        service.load_dataset(b"data", filename="data.csv")

    assert error.value.message == (
        "Unable to load the dataset. Check the file and try again."
    )
    assert error.value.details == "private loader detail"
    assert exception.call_count == 1
    assert "Unexpected dataset import failure" in exception.call_args.args[0]


def test_unexpected_processing_error_is_wrapped_and_logged(monkeypatch):
    exception = Mock()
    monkeypatch.setattr(logger, "exception", exception)
    service = ProcessingApplicationService(
        processor=FailingProcessor(RuntimeError("private engine detail"))
    )

    with pytest.raises(ProcessingError) as error:
        service.execute(pd.DataFrame({"id": [1]}))

    assert error.value.message == (
        "Dataset processing failed. Please try again. "
        "If the problem continues, check the application logs."
    )
    assert error.value.details == "private engine detail"
    assert exception.call_count == 1
    assert "Unexpected processing application failure" in exception.call_args.args[0]


def test_existing_processing_error_is_preserved_without_duplicate_logging(monkeypatch):
    expected = ProcessingError(
        "Dataset processing failed.",
        details="pipeline detail",
    )
    expected.__cause__ = RuntimeError("original pipeline failure")
    exception = Mock()
    error_log = Mock()
    monkeypatch.setattr(logger, "exception", exception)
    monkeypatch.setattr(logger, "error", error_log)
    service = ProcessingApplicationService(
        processor=FailingProcessor(expected)
    )

    with pytest.raises(ProcessingError) as error:
        service.execute(pd.DataFrame({"id": [1]}))

    assert error.value is expected
    assert exception.call_count == 0
    assert error_log.call_count == 0
