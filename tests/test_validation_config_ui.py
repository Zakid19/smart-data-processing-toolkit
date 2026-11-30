
"""Tests for pure validation configuration UI helpers."""

import pandas as pd
import pytest

from src.cleaning.cleaner import clean_dataset
from src.core.models import CleaningConfig, ValidationConfig
from src.validation.validator import validate_dataset
from ui.validation_config import (
    build_validation_config,
    get_post_cleaning_column_mapping,
    parse_allowed_values,
    parse_column_list,
)


def test_parse_column_list_removes_duplicates_and_whitespace():
    assert parse_column_list(
        " customer_id, email, customer_id "
    ) == [
        "customer_id",
        "email",
    ]


def test_post_cleaning_columns_follow_normalization_and_collision_rules():
    dataframe = pd.DataFrame(
        {
            "Customer Name": ["Ayu"],
            "customer-name": ["Budi"],
            "Age": [20],
        }
    )

    mapping = get_post_cleaning_column_mapping(
        dataframe
    )

    assert list(mapping) == [
        "customer_name",
        "customer_name_2",
        "age",
    ]


def test_post_cleaning_mapping_excludes_columns_selected_for_drop():
    dataframe = pd.DataFrame(
        {
            "Customer Name": ["Ayu"],
            "Temporary Field": [None],
            "Age": [20],
        }
    )

    cleaning = CleaningConfig(
        missing_value_strategies={
            "Temporary Field": "drop_column"
        }
    )

    mapping = get_post_cleaning_column_mapping(
        dataframe,
        cleaning,
    )

    assert list(mapping) == [
        "customer_name",
        "age",
    ]


def test_post_cleaning_mapping_preserves_names_when_normalization_disabled():
    dataframe = pd.DataFrame(
        {
            "Customer Name": ["Ayu"],
            "Age": [20],
        }
    )

    cleaning = CleaningConfig(
        normalize_column_names=False
    )

    mapping = get_post_cleaning_column_mapping(
        dataframe,
        cleaning,
    )

    assert list(mapping) == [
        "Customer Name",
        "Age",
    ]


def test_post_cleaning_mapping_rejects_duplicate_source_labels():
    dataframe = pd.DataFrame(
        [[1, 2]],
        columns=["value", "value"],
    )

    with pytest.raises(
        ValueError,
        match="duplicate source column labels",
    ):
        get_post_cleaning_column_mapping(
            dataframe
        )


def test_parse_allowed_values_uses_numeric_column_dtype():
    series = pd.Series(
        [1, 2, 3],
        dtype="int64",
    )

    assert parse_allowed_values(
        "1, 2, 3",
        series,
    ) == [1, 2, 3]


def test_parse_allowed_values_uses_boolean_column_dtype():
    series = pd.Series(
        [True, False],
        dtype="bool",
    )

    assert parse_allowed_values(
        "true, no",
        series,
    ) == [True, False]


def test_build_validation_config_creates_all_supported_rules():
    dataframe = pd.DataFrame(
        {
            "Customer ID": [1, 2],
            "Email Address": [
                "a@example.com",
                "b@example.com",
            ],
            "Age": [20, 30],
            "Status": [
                "active",
                "inactive",
            ],
        }
    )

    config = build_validation_config(
        dataframe,
        required_columns_text="customer_id, email_address",
        not_null_columns=[
            "customer_id",
            "email_address",
        ],
        data_types={
            "customer_id": "integer",
        },
        email_columns=[
            "email_address",
        ],
        numeric_min_inputs={
            "age": "18",
        },
        numeric_max_inputs={
            "age": "65",
        },
        allowed_value_inputs={
            "status": "active, inactive",
        },
    )

    assert isinstance(config, ValidationConfig)

    assert config.required_columns == [
        "customer_id",
        "email_address",
    ]

    assert config.not_null_columns == [
        "customer_id",
        "email_address",
    ]

    assert config.data_types == {
        "customer_id": "integer",
    }

    assert config.email_columns == [
        "email_address",
    ]

    assert config.numeric_min == {
        "age": 18.0,
    }

    assert config.numeric_max == {
        "age": 65.0,
    }

    assert config.allowed_values == {
        "status": [
            "active",
            "inactive",
        ],
    }


def test_build_validation_config_allows_required_columns_not_in_source():
    dataframe = pd.DataFrame(
        {
            "Customer ID": [1, 2],
        }
    )

    config = build_validation_config(
        dataframe,
        required_columns_text="customer_id, email_address",
    )

    assert config.required_columns == [
        "customer_id",
        "email_address",
    ]


def test_build_validation_config_rejects_unknown_rule_columns():
    dataframe = pd.DataFrame(
        {
            "Customer ID": [1, 2],
        }
    )

    with pytest.raises(
        ValueError,
        match="unknown post-cleaning columns",
    ):
        build_validation_config(
            dataframe,
            not_null_columns=[
                "email_address",
            ],
        )


def test_build_validation_config_rejects_invalid_numeric_constraints():
    dataframe = pd.DataFrame(
        {
            "Age": [20, 30],
        }
    )

    with pytest.raises(
        ValueError,
        match="Minimum value cannot exceed maximum",
    ):
        build_validation_config(
            dataframe,
            numeric_min_inputs={
                "age": "70",
            },
            numeric_max_inputs={
                "age": "18",
            },
        )


def test_build_validation_config_rejects_non_finite_numeric_constraints():
    dataframe = pd.DataFrame(
        {
            "Age": [20, 30],
        }
    )

    with pytest.raises(
        ValueError,
        match="must be finite",
    ):
        build_validation_config(
            dataframe,
            numeric_min_inputs={
                "age": "inf",
            },
        )


def test_validation_config_built_by_ui_helper_works_with_engine():
    dataframe = pd.DataFrame(
        {
            "Customer ID": [1, None, 3],
            "Email Address": [
                "valid@example.com",
                "invalid-email",
                "another@example.com",
            ],
            "Age": [20, 17, 30],
        }
    )

    cleaning_config = CleaningConfig(
        normalize_column_names=True,
        strip_whitespace=True,
    )

    cleaned, _ = clean_dataset(
        dataframe,
        cleaning_config,
    )

    config = build_validation_config(
        dataframe,
        cleaning_config,
        not_null_columns=[
            "customer_id",
        ],
        email_columns=[
            "email_address",
        ],
        numeric_min_inputs={
            "age": "18",
        },
    )

    result = validate_dataset(
        cleaned,
        config,
    )

    assert len(result.invalid_dataframe) == 1
    assert len(result.valid_dataframe) == 2
    assert len(result.errors) == 3


def test_parse_allowed_values_handles_numeric_values_in_object_columns():
    series = pd.Series(
        [1, 2, 3],
        dtype="object",
    )

    assert parse_allowed_values(
        "1, 2",
        series,
    ) == [1, 2]
