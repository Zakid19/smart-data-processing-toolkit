
"""Tests for pure Streamlit UI data formatting helpers."""

from ui.data_view import (
    build_column_profile_dataframe,
    build_missing_values_dataframe,
)


def test_build_column_profile_dataframe():
    profile = {
        "column_profiles": [
            {
                "column_name": "customer_name",
                "data_type": "object",
                "non_null_count": 8,
                "missing_count": 2,
                "missing_percentage": 20.0,
                "unique_count": 7,
                "sample_values": ["Ayu", "Budi"],
            }
        ]
    }

    result = build_column_profile_dataframe(profile)

    assert len(result) == 1
    assert result.loc[0, "Column"] == "customer_name"
    assert result.loc[0, "Missing"] == 2
    assert result.loc[0, "Sample Values"] == "Ayu, Budi"


def test_build_column_profile_dataframe_empty():
    result = build_column_profile_dataframe({})

    assert result.empty
    assert "Column" in result.columns


def test_build_missing_values_dataframe_sorted_descending():
    profile = {
        "missing_values_by_column": {
            "email": 1,
            "phone": 4,
            "name": 2,
        }
    }

    result = build_missing_values_dataframe(profile)

    assert result["Column"].tolist() == [
        "phone",
        "name",
        "email",
    ]

    assert result["Missing Values"].tolist() == [4, 2, 1]


def test_build_missing_values_dataframe_empty():
    result = build_missing_values_dataframe({})

    assert result.empty
    assert "Missing Values" in result.columns
