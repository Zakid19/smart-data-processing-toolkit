
"""Pure data formatting helpers used by the Streamlit UI."""

import pandas as pd


def build_column_profile_dataframe(profile: dict) -> pd.DataFrame:
    """Convert column profile records into a display-ready DataFrame."""

    records = profile.get("column_profiles", [])

    if not records:
        return pd.DataFrame(
            columns=[
                "Column",
                "Data Type",
                "Non-null",
                "Missing",
                "Missing %",
                "Unique",
                "Sample Values",
            ]
        )

    rows = []

    for item in records:
        rows.append(
            {
                "Column": item.get("column_name"),
                "Data Type": item.get("data_type"),
                "Non-null": item.get("non_null_count", 0),
                "Missing": item.get("missing_count", 0),
                "Missing %": item.get("missing_percentage", 0.0),
                "Unique": item.get("unique_count", 0),
                "Sample Values": ", ".join(
                    str(value)
                    for value in item.get("sample_values", [])
                ),
            }
        )

    return pd.DataFrame(rows)


def build_missing_values_dataframe(profile: dict) -> pd.DataFrame:
    """Convert missing-value counts into a display-ready DataFrame."""

    missing_values = profile.get(
        "missing_values_by_column",
        {},
    )

    if not missing_values:
        return pd.DataFrame(
            columns=["Column", "Missing Values"]
        )

    rows = [
        {
            "Column": str(column),
            "Missing Values": int(count),
        }
        for column, count in missing_values.items()
    ]

    return (
        pd.DataFrame(rows)
        .sort_values(
            by="Missing Values",
            ascending=False,
            kind="stable",
        )
        .reset_index(drop=True)
    )
