
"""End-to-end integration and regression tests for the application workflow."""

from io import BytesIO

import pandas as pd
import pytest

from src.application import DatasetApplicationService
from src.core.models import (
    DatasetMetadata,
    ProcessingConfig,
    ProcessingResult,
    TransformationConfig,
    ValidationConfig,
)
from src.utils.exceptions import ProcessingError
from ui.processing_config import build_processing_signature
from ui.session_state import (
    get_current_processing_result,
    get_dataset_state,
    get_or_create_dataset_profile,
    is_processing_result_current,
    store_dataset_state,
    store_processing_result,
)


CUSTOMERS_CSV = (
    b"Customer Name,Status,Email\n"
    b"Alice,active,alice@example.com\n"
    b"Bob,legacy,bob@example.com\n"
    b"Carol,inactive,bad-email\n"
)


def make_processing_config() -> ProcessingConfig:
    """Return a configuration that repairs one initial validation issue."""

    return ProcessingConfig(
        validation=ValidationConfig(
            allowed_values={"status": ["active", "inactive"]},
            email_columns=["email"],
        ),
        transformation=TransformationConfig(
            category_mappings={"status": {"legacy": "active"}},
        ),
    )


@pytest.fixture
def integrated_workflow():
    """Run the real import, profile, and processing services on a CSV fixture."""

    service = DatasetApplicationService()
    dataframe, metadata = service.load_dataset(
        CUSTOMERS_CSV,
        filename="customers.csv",
    )
    original = dataframe.copy(deep=True)
    profile = service.profile_dataset(dataframe)
    result = service.process_dataset(
        dataframe,
        make_processing_config(),
    )

    return service, dataframe, original, metadata, profile, result


def test_real_application_workflow_imports_profiles_and_processes_dataset(
    integrated_workflow,
):
    service, dataframe, original, metadata, profile, result = integrated_workflow

    assert metadata == DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=3,
        columns=3,
        size_bytes=len(CUSTOMERS_CSV),
        sheet_name=None,
    )
    assert profile["dataset_summary"]["total_rows"] == 3
    assert profile["dataset_summary"]["total_columns"] == 3

    assert isinstance(result, ProcessingResult)
    assert result.processing_status == "completed"
    assert list(result.processed_dataframe.columns) == [
        "customer_name",
        "status",
        "email",
    ]

    # Initial validation retains both records that need later attention.
    assert result.initial_validation_result.summary["invalid_records"] == 2
    assert len(result.initial_validation_result.invalid_dataframe) == 2

    # Transformation repairs Bob's status; Carol remains invalid by email.
    assert result.processed_dataframe.loc[1, "status"] == "active"
    assert result.final_validation_result.summary["valid_records"] == 2
    assert result.final_validation_result.summary["invalid_records"] == 1
    assert result.valid_dataframe["customer_name"].tolist() == ["Alice", "Bob"]
    assert result.invalid_dataframe["customer_name"].tolist() == ["Carol"]

    # All original rows remain available in the processed dataset.
    assert len(result.processed_dataframe) == len(dataframe) == 3
    pd.testing.assert_frame_equal(dataframe, original)


def test_application_exports_processed_valid_and_invalid_datasets_as_csv(
    integrated_workflow,
):
    service, _, _, _, _, result = integrated_workflow

    exports = {
        "processed": (result.processed_dataframe, 3),
        "valid": (result.valid_dataframe, 2),
        "invalid": (result.invalid_dataframe, 1),
    }

    for _, (expected_dataframe, expected_rows) in exports.items():
        content = service.export_dataset(expected_dataframe, "csv")
        restored = pd.read_csv(BytesIO(content))

        assert len(restored) == expected_rows
        assert list(restored.columns) == list(expected_dataframe.columns)


def test_application_exports_processed_valid_and_invalid_datasets_as_xlsx(
    integrated_workflow,
):
    service, _, _, _, _, result = integrated_workflow

    exports = (
        result.processed_dataframe,
        result.valid_dataframe,
        result.invalid_dataframe,
    )

    for expected_dataframe in exports:
        content = service.export_dataset(expected_dataframe, "xlsx")
        restored = pd.read_excel(BytesIO(content), engine="openpyxl")

        assert len(restored) == len(expected_dataframe)
        assert list(restored.columns) == list(expected_dataframe.columns)


def test_profile_processing_and_export_do_not_mutate_imported_dataset(
    integrated_workflow,
):
    service, dataframe, original, _, _, result = integrated_workflow

    service.export_dataset(result.processed_dataframe, "csv")

    pd.testing.assert_frame_equal(dataframe, original)


def test_processing_failure_preserves_imported_source_dataframe():
    service = DatasetApplicationService()
    dataframe, _ = service.load_dataset(
        CUSTOMERS_CSV,
        filename="customers.csv",
    )
    original = dataframe.copy(deep=True)

    invalid_config = ProcessingConfig(
        transformation=TransformationConfig(
            dtype_conversions={"unknown_column": "int"},
        )
    )

    with pytest.raises(ProcessingError):
        service.process_dataset(dataframe, invalid_config)

    pd.testing.assert_frame_equal(dataframe, original)


def test_replacing_dataset_invalidates_profile_and_processing_result(
    integrated_workflow,
):
    _, dataframe, _, metadata, profile, result = integrated_workflow
    state = {}
    config = make_processing_config()
    first_signature = build_processing_signature("dataset-v1", config)

    store_dataset_state(state, dataframe, metadata, "dataset-v1")
    state["dataset_profile"] = profile
    state["dataset_profile_signature"] = "dataset-v1"
    store_processing_result(state, result, first_signature, config)

    assert get_dataset_state(state) is not None
    assert is_processing_result_current(state, first_signature)
    assert get_current_processing_result(state, first_signature) is result

    replacement = pd.DataFrame(
        {
            "Customer Name": ["Diana"],
            "Status": ["active"],
            "Email": ["diana@example.com"],
        }
    )
    replacement_metadata = DatasetMetadata(
        filename="replacement.csv",
        file_format="csv",
        rows=1,
        columns=3,
        size_bytes=64,
    )

    store_dataset_state(
        state,
        replacement,
        replacement_metadata,
        "dataset-v2",
    )

    assert get_dataset_state(state) is not None
    assert state["dataset_signature"] == "dataset-v2"
    assert "dataset_profile" not in state
    assert "processing_result" not in state
    assert get_current_processing_result(state, first_signature) is None


def test_processing_result_is_not_current_after_configuration_changes(
    integrated_workflow,
):
    _, dataframe, _, metadata, _, result = integrated_workflow
    state = {}
    original_config = make_processing_config()
    original_signature = build_processing_signature(
        "dataset-v1",
        original_config,
    )

    store_dataset_state(state, dataframe, metadata, "dataset-v1")
    store_processing_result(
        state,
        result,
        original_signature,
        original_config,
    )

    changed_config = ProcessingConfig(
        validation=ValidationConfig(
            allowed_values={"status": ["active", "inactive", "pending"]},
            email_columns=["email"],
        ),
        transformation=TransformationConfig(
            category_mappings={"status": {"legacy": "pending"}},
        ),
    )
    changed_signature = build_processing_signature(
        "dataset-v1",
        changed_config,
    )

    assert changed_signature != original_signature
    assert is_processing_result_current(state, original_signature)
    assert not is_processing_result_current(state, changed_signature)
    assert get_current_processing_result(state, changed_signature) is None


def test_profile_cache_rebuilds_after_dataset_signature_changes():
    state = {}
    calls = []

    first = get_or_create_dataset_profile(
        state,
        "dataset-v1",
        lambda: calls.append("first") or {"rows": 3},
    )
    cached = get_or_create_dataset_profile(
        state,
        "dataset-v1",
        lambda: calls.append("unexpected") or {"rows": 99},
    )
    replacement = get_or_create_dataset_profile(
        state,
        "dataset-v2",
        lambda: calls.append("replacement") or {"rows": 1},
    )

    assert first == cached == {"rows": 3}
    assert replacement == {"rows": 1}
    assert calls == ["first", "replacement"]
    assert state["dataset_profile_signature"] == "dataset-v2"
