"""Tests for centralized dataset and processing session-state helpers."""

import pandas as pd
import pytest

from src.core.models import DatasetMetadata, ProcessingConfig, ProcessingResult
from ui.session_state import (
    clear_dataset_state,
    clear_processing_result,
    get_current_processing_result,
    get_dataset_state,
    get_or_create_dataset_profile,
    is_processing_result_current,
    store_dataset_state,
    store_processing_result,
)


def make_metadata():
    return DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=2,
        columns=1,
        size_bytes=16,
    )


def make_result():
    dataframe = pd.DataFrame({"name": ["Alice"]})

    return ProcessingResult(
        processed_dataframe=dataframe,
        valid_dataframe=dataframe.copy(),
        invalid_dataframe=dataframe.iloc[0:0].copy(),
        processing_status="completed",
    )


def test_store_dataset_state_copies_dataframe_and_invalidates_dependents():
    state = {
        "cleaning_config": object(),
        "processing_result": make_result(),
        "processing_result_signature": "old",
    }

    dataframe = pd.DataFrame({"name": ["Alice", "Bob"]})

    store_dataset_state(
        state,
        dataframe,
        make_metadata(),
        "dataset-v1",
    )

    assert state["dataset_signature"] == "dataset-v1"
    assert state["dataset_dataframe"] is not dataframe

    pd.testing.assert_frame_equal(
        state["dataset_dataframe"],
        dataframe,
    )

    assert "cleaning_config" not in state
    assert "processing_result" not in state


def test_get_dataset_state_returns_dataframe_and_metadata():
    state = {}
    dataframe = pd.DataFrame({"name": ["Alice"]})
    metadata = make_metadata()

    store_dataset_state(
        state,
        dataframe,
        metadata,
        "dataset-v1",
    )

    stored_dataframe, stored_metadata = get_dataset_state(state)

    assert stored_metadata is metadata

    pd.testing.assert_frame_equal(
        stored_dataframe,
        dataframe,
    )


def test_get_dataset_state_returns_none_when_state_is_incomplete():
    assert get_dataset_state(
        {"dataset_dataframe": pd.DataFrame()}
    ) is None


def test_clear_dataset_state_removes_dataset_and_dependent_keys():
    state = {
        "dataset_signature": "sig",
        "dataset_dataframe": pd.DataFrame(),
        "dataset_metadata": make_metadata(),
        "cleaning_config": object(),
        "processing_result": make_result(),
        "unrelated_ui_preference": "keep",
    }

    clear_dataset_state(state)

    assert "dataset_signature" not in state
    assert "cleaning_config" not in state
    assert "processing_result" not in state
    assert state["unrelated_ui_preference"] == "keep"


def test_profile_is_cached_for_matching_dataset_signature():
    state = {}
    calls = []

    def factory():
        calls.append(True)
        return {"rows": 2}

    first = get_or_create_dataset_profile(
        state,
        "sig-1",
        factory,
    )

    second = get_or_create_dataset_profile(
        state,
        "sig-1",
        factory,
    )

    assert first == second == {"rows": 2}
    assert len(calls) == 1


def test_profile_is_rebuilt_when_dataset_signature_changes():
    state = {}

    get_or_create_dataset_profile(
        state,
        "sig-1",
        lambda: {"rows": 2},
    )

    updated = get_or_create_dataset_profile(
        state,
        "sig-2",
        lambda: {"rows": 5},
    )

    assert updated == {"rows": 5}
    assert state["dataset_profile_signature"] == "sig-2"


def test_processing_result_is_available_only_for_matching_signature():
    state = {}
    result = make_result()
    config = ProcessingConfig()

    store_processing_result(
        state,
        result,
        "process-v1",
        config,
    )

    assert is_processing_result_current(
        state,
        "process-v1",
    ) is True

    assert get_current_processing_result(
        state,
        "process-v1",
    ) is result

    assert is_processing_result_current(
        state,
        "process-v2",
    ) is False

    assert get_current_processing_result(
        state,
        "process-v2",
    ) is None


def test_clear_processing_result_removes_result_and_signature():
    state = {}

    store_processing_result(
        state,
        make_result(),
        "process-v1",
        ProcessingConfig(),
    )

    clear_processing_result(state)

    assert "processing_result" not in state
    assert "processing_result_signature" not in state
    assert "processing_config" not in state


def test_store_dataset_state_rejects_invalid_metadata():
    with pytest.raises(
        TypeError,
        match="DatasetMetadata",
    ):
        store_dataset_state(
            {},
            pd.DataFrame(),
            {},
            "dataset-v1",
        )


def test_store_processing_result_rejects_invalid_config():
    with pytest.raises(
        TypeError,
        match="ProcessingConfig",
    ):
        store_processing_result(
            {},
            make_result(),
            "process-v1",
            {},
        )
