"""Tests for processing configuration assembly and signatures."""

import pandas as pd
import pytest

from src.core.models import (
    CleaningConfig,
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)
from ui.processing_config import (
    build_processing_config,
    build_processing_signature,
)


def test_build_processing_config_uses_safe_defaults():
    config = build_processing_config()

    assert isinstance(config, ProcessingConfig)
    assert isinstance(config.cleaning, CleaningConfig)
    assert isinstance(config.validation, ValidationConfig)
    assert isinstance(config.transformation, TransformationConfig)


def test_build_processing_config_preserves_supplied_configurations():
    cleaning = CleaningConfig(remove_duplicates=True)

    validation = ValidationConfig(
        not_null_columns=["email"]
    )

    transformation = TransformationConfig(
        dtype_conversions={"age": "Int64"}
    )

    config = build_processing_config(
        cleaning,
        validation,
        transformation,
    )

    assert config.cleaning is cleaning
    assert config.validation is validation
    assert config.transformation is transformation


def test_build_processing_config_rejects_invalid_cleaning_type():
    with pytest.raises(
        TypeError,
        match="Cleaning configuration",
    ):
        build_processing_config(
            cleaning={"remove_duplicates": True}
        )


def test_build_processing_config_rejects_invalid_validation_type():
    with pytest.raises(
        TypeError,
        match="Validation configuration",
    ):
        build_processing_config(
            validation={"email_columns": ["email"]}
        )


def test_build_processing_config_rejects_invalid_transformation_type():
    with pytest.raises(
        TypeError,
        match="Transformation configuration",
    ):
        build_processing_config(
            transformation={"drop_columns": ["x"]}
        )


def test_processing_signature_is_deterministic():
    config = ProcessingConfig(
        cleaning=CleaningConfig(remove_duplicates=True),
        validation=ValidationConfig(email_columns=["email"]),
    )

    first = build_processing_signature(
        "dataset-123",
        config,
    )

    second = build_processing_signature(
        "dataset-123",
        config,
    )

    assert first == second


def test_processing_signature_changes_when_dataset_changes():
    config = ProcessingConfig()

    first = build_processing_signature(
        "dataset-a",
        config,
    )

    second = build_processing_signature(
        "dataset-b",
        config,
    )

    assert first != second


def test_processing_signature_changes_when_configuration_changes():
    first_config = ProcessingConfig(
        cleaning=CleaningConfig(remove_duplicates=False)
    )

    second_config = ProcessingConfig(
        cleaning=CleaningConfig(remove_duplicates=True)
    )

    first = build_processing_signature(
        "dataset-a",
        first_config,
    )

    second = build_processing_signature(
        "dataset-a",
        second_config,
    )

    assert first != second


def test_processing_signature_rejects_invalid_config_type():
    with pytest.raises(
        TypeError,
        match="ProcessingConfig",
    ):
        build_processing_signature(
            "dataset-a",
            {},
        )


def test_processing_config_runs_through_data_processor():
    from src.core.processor import DataProcessor

    dataframe = pd.DataFrame(
        {
            "Customer Age": [20, 17],
            "Email": [
                "valid@example.com",
                "also-valid@example.com",
            ],
        }
    )

    original = dataframe.copy(deep=True)

    config = build_processing_config(
        cleaning=CleaningConfig(),
        validation=ValidationConfig(
            numeric_min={"customer_age": 18}
        ),
        transformation=TransformationConfig(),
    )

    result = DataProcessor().process(
        dataframe.copy(deep=True),
        config,
    )

    assert result.processing_status == "completed"
    assert len(result.processed_dataframe) == 2
    assert len(result.valid_dataframe) == 1
    assert len(result.invalid_dataframe) == 1

    assert dataframe.equals(original)


def test_processing_signature_changes_for_each_processing_section():
    base = ProcessingConfig()

    cleaning_changed = ProcessingConfig(
        cleaning=CleaningConfig(remove_duplicates=True)
    )

    validation_changed = ProcessingConfig(
        validation=ValidationConfig(
            not_null_columns=["email"]
        )
    )

    transformation_changed = ProcessingConfig(
        transformation=TransformationConfig(
            drop_columns=["temporary"]
        )
    )

    base_signature = build_processing_signature(
        "dataset",
        base,
    )

    assert (
        build_processing_signature(
            "dataset",
            cleaning_changed,
        )
        != base_signature
    )

    assert (
        build_processing_signature(
            "dataset",
            validation_changed,
        )
        != base_signature
    )

    assert (
        build_processing_signature(
            "dataset",
            transformation_changed,
        )
        != base_signature
    )


def test_build_processing_config_creates_independent_default_instances():
    first = build_processing_config()
    second = build_processing_config()

    assert first.cleaning is not second.cleaning
    assert first.validation is not second.validation
    assert first.transformation is not second.transformation
