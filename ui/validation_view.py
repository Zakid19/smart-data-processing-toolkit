"""Streamlit interface for configuring dataset validation."""

import pandas as pd
import streamlit as st

from src.core.models import CleaningConfig, ValidationConfig
from ui.validation_config import (
    build_validation_config,
    get_post_cleaning_column_mapping,
)


DATA_TYPE_OPTIONS = {
    "No data type rule": "",
    "String": "string",
    "Integer": "integer",
    "Float / Numeric": "float",
    "Boolean": "boolean",
    "Date / Datetime": "datetime",
}


def render_validation_configuration(
    dataframe: pd.DataFrame,
) -> None:
    """Render validation controls and save a ValidationConfig."""

    st.subheader("Data Validation Configuration")
    st.caption(
        "Tentukan aturan untuk memeriksa struktur dan isi records. Initial "
        "Validation hanya mengidentifikasi masalah; records tidak dihapus "
        "pada tahap ini dan masih dapat diperbaiki melalui Transformation."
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
    cleaning_signature = repr(cleaning_config)

    previous_signature = st.session_state.get(
        "validation_cleaning_signature"
    )

    if (
        previous_signature is not None
        and previous_signature != cleaning_signature
    ):
        st.session_state.pop("validation_config", None)
        st.session_state.pop("validation_config_saved", None)
        st.session_state.pop("validation_cleaning_signature", None)

        st.warning(
            "Konfigurasi Data Cleaning telah berubah. Validation rules "
            "sebelumnya dihapus karena referensi nama column mungkin sudah "
            "tidak sesuai dengan struktur dataset setelah cleaning."
        )

    if not columns:
        st.warning(
            "Tidak ada column yang tersedia untuk Validation setelah operasi "
            "Data Cleaning. Periksa kembali konfigurasi Data Cleaning."
        )
        return

    with st.container(border=True):
        st.markdown("**Post-cleaning schema**")
        st.caption(
            "Nama column berikut mengikuti struktur dataset setelah Data Cleaning. "
            "Jika Normalize column names aktif, gunakan nama yang sudah dinormalisasi."
        )

        schema_col1, schema_col2 = st.columns(2)

        with schema_col1:
            st.metric("Available columns", len(columns))

        with schema_col2:
            st.metric("Columns with data", len(column_mapping))

    with st.form("validation_configuration_form"):
        st.markdown("#### Structural validation")
        st.caption(
            "Atur column yang wajib tersedia dan wajib memiliki value."
        )

        required_columns_text = st.text_input(
            "Required columns",
            placeholder="customer_id, email, order_date",
            help=(
                "Masukkan nama column yang wajib tersedia, pisahkan dengan koma. "
                "Jika column tidak ditemukan setelah cleaning, processing akan "
                "dihentikan pada structural validation."
            ),
        )

        not_null_columns = st.multiselect(
            "Columns yang tidak boleh memiliki missing values",
            options=columns,
            help=(
                "Records dengan missing values pada column yang dipilih "
                "akan ditandai sebagai invalid."
            ),
        )

        st.divider()
        st.markdown("#### Column-level validation rules")
        st.caption("Tambahkan aturan spesifik untuk setiap column.")

        email_candidates = [
            column
            for column, series in column_mapping.items()
            if (
                pd.api.types.is_string_dtype(series.dtype)
                or pd.api.types.is_object_dtype(series.dtype)
            )
        ]

        email_columns = st.multiselect(
            "Columns yang harus berisi email address valid",
            options=email_candidates,
        )

        data_types: dict[str, str] = {}
        numeric_min_inputs: dict[str, str] = {}
        numeric_max_inputs: dict[str, str] = {}
        allowed_value_inputs: dict[str, str] = {}
        date_format_inputs: dict[str, str] = {}

        for index, (column, series) in enumerate(column_mapping.items()):
            with st.expander(f"Rules for {column} · {series.dtype}"):
                selected_type_label = st.selectbox(
                    "Expected data type",
                    options=list(DATA_TYPE_OPTIONS),
                    index=0,
                    key=f"validation_type_{index}",
                )

                selected_type = DATA_TYPE_OPTIONS[selected_type_label]

                if selected_type:
                    data_types[column] = selected_type

                if selected_type in {"datetime", "date"}:
                    date_format_inputs[column] = st.text_input(
                        "Expected date format (optional)",
                        placeholder="%Y-%m-%d",
                        key=f"validation_date_format_{index}",
                        help=(
                            "Gunakan Python strftime directives. Kosongkan jika "
                            "Pandas boleh melakukan date parsing tanpa format tetap."
                        ),
                    )

                min_col, max_col = st.columns(2)

                with min_col:
                    numeric_min_inputs[column] = st.text_input(
                        "Minimum numeric value (optional)",
                        placeholder="Contoh: 0",
                        key=f"validation_min_{index}",
                    )

                with max_col:
                    numeric_max_inputs[column] = st.text_input(
                        "Maximum numeric value (optional)",
                        placeholder="Contoh: 1000000",
                        key=f"validation_max_{index}",
                    )

                allowed_value_inputs[column] = st.text_input(
                    "Allowed values (optional, comma-separated)",
                    placeholder="active, inactive, pending",
                    key=f"validation_allowed_{index}",
                    help=(
                        "Value akan dibaca mengikuti data type column saat ini. "
                        "Gunakan CSV-style quotes untuk value yang mengandung koma."
                    ),
                )

        submitted = st.form_submit_button(
            "Save Validation Configuration",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        try:
            config = build_validation_config(
                dataframe,
                cleaning_config,
                required_columns_text=required_columns_text,
                not_null_columns=not_null_columns,
                data_types=data_types,
                email_columns=email_columns,
                numeric_min_inputs=numeric_min_inputs,
                numeric_max_inputs=numeric_max_inputs,
                allowed_value_inputs=allowed_value_inputs,
                date_format_inputs=date_format_inputs,
            )

            st.session_state["validation_config"] = config
            st.session_state["validation_config_saved"] = True
            st.session_state["validation_cleaning_signature"] = (
                cleaning_signature
            )

            st.success("Validation Configuration berhasil disimpan.")

        except (TypeError, ValueError) as exc:
            st.session_state.pop("validation_config", None)
            st.session_state["validation_config_saved"] = False
            st.session_state.pop("validation_cleaning_signature", None)

            st.error(str(exc))

    config = st.session_state.get("validation_config")

    if isinstance(config, ValidationConfig):
        st.divider()
        st.markdown("#### Saved validation configuration")
        st.caption(
            "Daftar Validation rules yang akan digunakan saat processing."
        )

        summary_rows = []

        for column in config.required_columns:
            summary_rows.append(
                {
                    "Rule": "Required column",
                    "Column": column,
                    "Value": "Wajib tersedia",
                }
            )

        for column in config.not_null_columns:
            summary_rows.append(
                {
                    "Rule": "Not null",
                    "Column": column,
                    "Value": "Value wajib tersedia",
                }
            )

        for column, expected_type in config.data_types.items():
            summary_rows.append(
                {
                    "Rule": "Data type",
                    "Column": column,
                    "Value": expected_type,
                }
            )

        for column in config.email_columns:
            summary_rows.append(
                {
                    "Rule": "Email format",
                    "Column": column,
                    "Value": "Valid email",
                }
            )

        for column, value in config.numeric_min.items():
            summary_rows.append(
                {
                    "Rule": "Minimum",
                    "Column": column,
                    "Value": value,
                }
            )

        for column, value in config.numeric_max.items():
            summary_rows.append(
                {
                    "Rule": "Maximum",
                    "Column": column,
                    "Value": value,
                }
            )

        for column, values in config.allowed_values.items():
            summary_rows.append(
                {
                    "Rule": "Allowed values",
                    "Column": column,
                    "Value": ", ".join(map(str, values)),
                }
            )

        for column, date_format in config.date_formats.items():
            summary_rows.append(
                {
                    "Rule": "Date format",
                    "Column": column,
                    "Value": date_format,
                }
            )

        if summary_rows:
            st.dataframe(
                pd.DataFrame(summary_rows),
                use_container_width=True,
                hide_index=True,
            )

        else:
            st.info("Belum ada Validation rules yang dikonfigurasi.")

        missing_required = [
            column
            for column in config.required_columns
            if column not in columns
        ]

        if missing_required:
            st.warning(
                "Required columns berikut tidak ditemukan pada dataset saat ini: "
                + ", ".join(missing_required)
                + ". Processing akan berhenti pada structural validation."
            )

    else:
        st.info(
            "Atur Validation rules di atas, lalu pilih "
            "Save Validation Configuration."
        )
