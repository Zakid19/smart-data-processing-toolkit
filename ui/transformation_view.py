"""Streamlit interface for configuring dataset transformations."""

import pandas as pd
import streamlit as st

from src.core.models import CleaningConfig, TransformationConfig
from ui.transformation_config import build_transformation_config
from ui.validation_config import get_post_cleaning_column_mapping


DTYPE_OPTIONS = [
    "No conversion",
    "string",
    "str",
    "int",
    "int64",
    "Int64",
    "float",
    "float64",
    "numeric",
    "bool",
    "boolean",
    "datetime",
    "date",
    "category",
]


def render_transformation_configuration(dataframe: pd.DataFrame) -> None:
    """Render transformation controls and save a TransformationConfig."""

    st.subheader("Data Transformation Configuration")
    st.caption(
        "Atur perubahan data type, standardisasi category, date parsing, "
        "operasi numeric, penggantian nama column, dan penghapusan column "
        "sebelum menghasilkan processed dataset."
    )

    cleaning_config = st.session_state.get("cleaning_config")

    if not isinstance(cleaning_config, CleaningConfig):
        cleaning_config = CleaningConfig()

    try:
        column_mapping = get_post_cleaning_column_mapping(
            dataframe,
            cleaning_config,
        )

    except (TypeError, ValueError) as exc:
        st.error(str(exc))
        return

    columns = list(column_mapping)

    if not columns:
        st.warning(
            "Tidak ada column yang tersedia untuk Transformation setelah "
            "operasi Data Cleaning yang dipilih."
        )
        return

    with st.container(border=True):
        st.markdown("**Post-cleaning schema**")
        st.caption(
            "Transformation rules menggunakan nama column setelah Data Cleaning. "
            "Rename dan Drop column diterapkan pada akhir tahap Transformation."
        )

        schema_col1, schema_col2 = st.columns(2)

        with schema_col1:
            st.metric("Available columns", len(columns))

        with schema_col2:
            st.metric("Transformation targets", len(columns))

    cleaning_signature = repr(cleaning_config)

    previous_signature = st.session_state.get(
        "transformation_cleaning_signature"
    )

    if (
        previous_signature is not None
        and previous_signature != cleaning_signature
    ):
        st.session_state.pop("transformation_config", None)
        st.session_state.pop("transformation_config_saved", None)
        st.session_state.pop("transformation_cleaning_signature", None)

        st.warning(
            "Konfigurasi Data Cleaning berubah. Transformation Configuration "
            "sebelumnya dihapus karena referensi column mungkin sudah tidak sesuai."
        )

    with st.form("transformation_configuration_form"):
        st.markdown("#### Column transformation rules")
        st.caption(
            "Buka pengaturan setiap column untuk memilih operasi yang diperlukan."
        )

        dtype_conversions: dict[str, str] = {}
        category_mapping_inputs: dict[str, str] = {}
        date_format_inputs: dict[str, str] = {}
        numeric_rounding_inputs: dict[str, str] = {}
        numeric_multiplier_inputs: dict[str, str] = {}
        rename_inputs: dict[str, str] = {}
        drop_columns: list[str] = []

        for index, (column, series) in enumerate(column_mapping.items()):
            with st.expander(f"Transform {column} · {series.dtype}"):
                selected_dtype = st.selectbox(
                    "Target data type",
                    options=DTYPE_OPTIONS,
                    index=0,
                    key=f"transform_dtype_{index}",
                )

                if selected_dtype != "No conversion":
                    dtype_conversions[column] = selected_dtype

                if selected_dtype in {"datetime", "date"}:
                    date_format_inputs[column] = st.text_input(
                        "Date format",
                        placeholder="%Y-%m-%d",
                        key=f"transform_date_format_{index}",
                        help=(
                            "Diperlukan saat mengubah text menjadi datetime. "
                            "Contoh: %d/%m/%Y untuk tanggal 22/11/2026."
                        ),
                    )

                category_mapping_inputs[column] = st.text_area(
                    "Category mapping (satu mapping per baris)",
                    placeholder="JAKARTA => Jakarta\njakarta => Jakarta",
                    key=f"transform_mapping_{index}",
                    help=(
                        "Gunakan format: existing value => standardized value."
                    ),
                    height=90,
                )

                numeric_col1, numeric_col2 = st.columns(2)

                with numeric_col1:
                    numeric_multiplier_inputs[column] = st.text_input(
                        "Numeric multiplier (optional)",
                        placeholder="Contoh: 1000",
                        key=f"transform_multiplier_{index}",
                        help=(
                            "Diterapkan setelah data type conversion. "
                            "Memerlukan source column atau target data type numeric."
                        ),
                    )

                with numeric_col2:
                    numeric_rounding_inputs[column] = st.text_input(
                        "Decimal places (optional)",
                        placeholder="Contoh: 2",
                        key=f"transform_rounding_{index}",
                        help=(
                            "Gunakan bilangan bulat non-negatif, misalnya 2."
                        ),
                    )

                rename_inputs[column] = st.text_input(
                    "Rename column to (optional)",
                    value=column,
                    key=f"transform_rename_{index}",
                )

                should_drop = st.checkbox(
                    "Drop this column after transformation",
                    value=False,
                    key=f"transform_drop_{index}",
                )

                if should_drop:
                    drop_columns.append(column)

        submitted = st.form_submit_button(
            "Save Transformation Configuration",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        try:
            config = build_transformation_config(
                dataframe,
                cleaning_config,
                dtype_conversions=dtype_conversions,
                category_mapping_inputs=category_mapping_inputs,
                date_format_inputs=date_format_inputs,
                numeric_rounding_inputs=numeric_rounding_inputs,
                numeric_multiplier_inputs=numeric_multiplier_inputs,
                rename_inputs=rename_inputs,
                drop_columns=drop_columns,
            )

            st.session_state["transformation_config"] = config
            st.session_state["transformation_config_saved"] = True
            st.session_state["transformation_cleaning_signature"] = (
                cleaning_signature
            )

            st.success("Transformation Configuration berhasil disimpan.")

        except (TypeError, ValueError) as exc:
            st.session_state.pop("transformation_config", None)
            st.session_state["transformation_config_saved"] = False
            st.session_state.pop("transformation_cleaning_signature", None)

            st.error(str(exc))

    config = st.session_state.get("transformation_config")

    if not isinstance(config, TransformationConfig):
        st.info(
            "Atur Transformation rules di atas, lalu pilih "
            "Save Transformation Configuration."
        )
        return

    st.divider()
    st.markdown("#### Saved transformation configuration")
    st.caption("Ringkasan operasi Transformation yang akan dijalankan.")

    summary_rows = []

    for column, target_type in config.dtype_conversions.items():
        summary_rows.append(
            {
                "Operation": "Data type conversion",
                "Column": column,
                "Value": target_type,
            }
        )

    for column, mappings in config.category_mappings.items():
        summary_rows.append(
            {
                "Operation": "Category mapping",
                "Column": column,
                "Value": "; ".join(
                    f"{source} → {target}"
                    for source, target in mappings.items()
                ),
            }
        )

    for column, date_format in config.date_formats.items():
        summary_rows.append(
            {
                "Operation": "Date format",
                "Column": column,
                "Value": date_format,
            }
        )

    for column, multiplier in config.numeric_multipliers.items():
        summary_rows.append(
            {
                "Operation": "Numeric multiplier",
                "Column": column,
                "Value": multiplier,
            }
        )

    for column, decimals in config.numeric_rounding.items():
        summary_rows.append(
            {
                "Operation": "Numeric rounding",
                "Column": column,
                "Value": decimals,
            }
        )

    for column, new_name in config.rename_columns.items():
        summary_rows.append(
            {
                "Operation": "Rename column",
                "Column": column,
                "Value": new_name,
            }
        )

    for column in config.drop_columns:
        summary_rows.append(
            {
                "Operation": "Drop column",
                "Column": column,
                "Value": "Remove",
            }
        )

    if summary_rows:
        st.dataframe(
            pd.DataFrame(summary_rows),
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info(
            "Belum ada Transformation operations yang dikonfigurasi."
        )

    if config.drop_columns:
        st.warning(
            "Column berikut akan dihapus dari processed dataset: "
            + ", ".join(config.drop_columns)
            + ". Dataset asli yang di-upload tetap tidak berubah."
        )
