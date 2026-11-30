"""Centralized Streamlit session-state helpers for dataset workflows.

This module belongs to the Presentation Layer. It does not import Streamlit
so its state lifecycle rules can be tested with ordinary mutable mappings.
"""

from collections.abc import Callable, MutableMapping
from typing import Any

import pandas as pd

from src.core.models import DatasetMetadata, ProcessingConfig, ProcessingResult


DATASET_STATE_KEYS = (
    "dataset_signature",
    "dataset_dataframe",
    "dataset_metadata",
    "dataset_profile",
    "dataset_profile_signature",
)

DATASET_DEPENDENT_STATE_KEYS = (
    "cleaning_config",
    "cleaning_config_saved",
    "validation_config",
    "validation_config_saved",
    "validation_cleaning_signature",
    "transformation_config",
    "transformation_config_saved",
    "transformation_cleaning_signature",
    "processing_config",
    "processing_result",
    "processing_result_signature",
)


def clear_dataset_state(state: MutableMapping[str, Any]) -> None:
    """Clear the active dataset and every state value derived from it."""

    for key in DATASET_STATE_KEYS + DATASET_DEPENDENT_STATE_KEYS:
        state.pop(key, None)


def store_dataset_state(
    state: MutableMapping[str, Any],
    dataframe: pd.DataFrame,
    metadata: DatasetMetadata,
    signature: str,
) -> None:
    """Store a new dataset and invalidate all dataset-dependent state."""

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a Pandas DataFrame.")

    if not isinstance(metadata, DatasetMetadata):
        raise TypeError("metadata must be a DatasetMetadata instance.")

    if not signature:
        raise ValueError("A non-empty dataset signature is required.")

    clear_dataset_state(state)

    state["dataset_signature"] = signature
    state["dataset_dataframe"] = dataframe.copy(deep=True)
    state["dataset_metadata"] = metadata


def get_dataset_state(
    state: MutableMapping[str, Any],
) -> tuple[pd.DataFrame, DatasetMetadata] | None:
    """Return the active dataset and metadata when both are available."""

    dataframe = state.get("dataset_dataframe")
    metadata = state.get("dataset_metadata")

    if not isinstance(dataframe, pd.DataFrame):
        return None

    if not isinstance(metadata, DatasetMetadata):
        return None

    return dataframe, metadata


def get_or_create_dataset_profile(
    state: MutableMapping[str, Any],
    signature: str,
    profile_factory: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    """Cache a profile against the active dataset signature."""

    if not signature:
        raise ValueError("A non-empty dataset signature is required.")

    cached_profile = state.get("dataset_profile")
    cached_signature = state.get("dataset_profile_signature")

    if isinstance(cached_profile, dict) and cached_signature == signature:
        return cached_profile

    profile = profile_factory()

    if not isinstance(profile, dict):
        raise TypeError("The profile factory must return a dictionary.")

    state["dataset_profile"] = profile
    state["dataset_profile_signature"] = signature

    return profile


def store_processing_result(
    state: MutableMapping[str, Any],
    result: ProcessingResult,
    signature: str,
    config: ProcessingConfig,
) -> None:
    """Store a processing result with the dataset/configuration signature."""

    if not isinstance(result, ProcessingResult):
        raise TypeError("result must be a ProcessingResult instance.")

    if not signature:
        raise ValueError("A non-empty processing signature is required.")

    if not isinstance(config, ProcessingConfig):
        raise TypeError("config must be a ProcessingConfig instance.")

    state["processing_result"] = result
    state["processing_result_signature"] = signature
    state["processing_config"] = config


def is_processing_result_current(
    state: MutableMapping[str, Any],
    current_signature: str,
) -> bool:
    """Return whether a saved processing result matches current inputs."""

    result = state.get("processing_result")

    return (
        isinstance(result, ProcessingResult)
        and bool(current_signature)
        and state.get("processing_result_signature") == current_signature
    )


def get_current_processing_result(
    state: MutableMapping[str, Any],
    current_signature: str,
) -> ProcessingResult | None:
    """Return the processing result only when its signature is current."""

    if not is_processing_result_current(state, current_signature):
        return None

    result = state.get("processing_result")
    return result if isinstance(result, ProcessingResult) else None


def clear_processing_result(state: MutableMapping[str, Any]) -> None:
    """Clear the result and its associated signature/configuration."""

    for key in (
        "processing_result",
        "processing_result_signature",
        "processing_config",
    ):
        state.pop(key, None)
