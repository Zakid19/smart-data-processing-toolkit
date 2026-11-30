"""Streamlit interface for configuring dataset cleaning."""

import pandas as pd
import streamlit as st

from src.core.models import CleaningConfig
from ui.cleaning_config import (
    build_cleaning_config,
    estimate_cleaning_impact,
)

STRATEGY_LABELS = {
    "leave": "Biarkan missing values",
    "drop_rows": "Hapus rows yang memiliki missing values",
    "drop_column": "Hapus column ini",
    "mean": "Isi dengan mean",
    "median": "Isi dengan median",
    "mode": "Isi dengan mode (nilai paling sering muncul)",
    "constant": "Isi dengan custom value",
}


def _column_display_name(column: object) -> str:
    return str(column)


def render_cleaning_configuration(dataframe: pd.DataFrame) -> None:
    """Render cleaning controls and save a CleaningConfig to session state."""

    st.subheader("Data Cleaning Configuration")
    st.caption(
        "Atur cara menangani missing values, duplicate rows, whitespace, "
        "dan penamaan column. Semua perubahan diterapkan pada working copy, "
        "bukan pada file asli yang di-upload."
    )

    duplicate_column_labels = bool(dataframe.columns.duplicated().any())
    if duplicate_column_labels:
        st.warning(
            "Dataset memiliki duplicate column labels. Cleaning engine belum "
            "dapat menerapkan Trim whitespace atau strategi missing values "
            "per-column dengan aman pada kondisi ini. Anda tetap dapat "
            "mengaktifkan Normalize column names agar nama column menjadi unik."
        )

    missing_columns = [
        column
        for column in dataframe.columns
        if not duplicate_column_labels and dataframe[column].isna().any()
    ]

    with st.form("cleaning_configuration_form"):
        with st.container(border=True):
            st.markdown("#### General cleaning options")
            st.caption(
                "Tentukan operasi dasar yang akan dijalankan sebelum "
                "Validation dan Transformation."
            )

            option_col1, option_col2 = st.columns(2)

            with option_col1:
                strip_whitespace = st.checkbox(
                    "Trim whitespace pada text values",
                    value=not duplicate_column_labels,
                    disabled=duplicate_column_labels,
                    help=(
                        "Menghapus whitespace di awal dan akhir nilai text. "
                        "Dijalankan sebelum penanganan missing values."
                    ),
                )

                normalize_column_names = st.checkbox(
                    "Normalize column names ke snake_case",
                    value=True,
                    help=(
                        "Contoh: 'Customer Name' menjadi 'customer_name'. "
                        "Operasi ini dijalankan setelah missing-value handling."
                    ),
                )

            with option_col2:
                remove_duplicates = st.checkbox(
                    "Remove duplicate rows",
                    value=False,
                    help=(
                        "Mempertahankan kemunculan pertama dan menghapus "
                        "baris identik berikutnya dari processed dataset."
                    ),
                )

        st.markdown("#### Missing-value strategies")
        st.caption(
            "Pilih strategi untuk setiap column yang memiliki missing values."
        )

        strategies: dict[object, str] = {}
        constant_inputs: dict[object, str] = {}

        if not missing_columns:
            st.info(
                "Tidak ditemukan column dengan missing values, atau pengaturan "
                "per-column tidak tersedia karena duplicate column labels."
            )
        else:
            st.caption(
                "Nama column di bawah mengacu pada nama asli dari dataset "
                "yang di-upload. Column normalization dilakukan setelah tahap ini."
            )

            for index, column in enumerate(missing_columns):
                series = dataframe[column]
                missing_count = int(series.isna().sum())
                numeric_column = pd.api.types.is_numeric_dtype(series.dtype)

                with st.container(border=True):
                    header_col, count_col = st.columns([3, 1])

                    with header_col:
                        st.markdown(f"**{_column_display_name(column)}**")
                        st.caption(f"Data type: `{series.dtype}`")

                    with count_col:
                        st.metric("Missing values", f"{missing_count:,}")

                    strategy_options = [
                        "leave",
                        "drop_rows",
                        "drop_column",
                        "mode",
                        "constant",
                    ]

                    if numeric_column:
                        strategy_options[3:3] = ["mean", "median"]

                    selected_strategy = st.selectbox(
                        f"Strategy untuk {_column_display_name(column)}",
                        options=strategy_options,
                        format_func=lambda value: STRATEGY_LABELS[value],
                        index=0,
                        key=f"cleaning_strategy_{index}",
                    )

                    strategies[column] = selected_strategy

                    if selected_strategy == "constant":
                        constant_inputs[column] = st.text_input(
                            f"Custom value untuk {_column_display_name(column)}",
                            key=f"cleaning_constant_{index}",
                            help=(
                                "Value akan dikonversi agar sesuai dengan "
                                "data type column saat konfigurasi disimpan."
                            ),
                        )

        submitted = st.form_submit_button(
            "Save Cleaning Configuration",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        try:
            config = build_cleaning_config(
                dataframe,
                strip_whitespace=strip_whitespace,
                normalize_column_names=normalize_column_names,
                remove_duplicates=remove_duplicates,
                missing_value_strategies=strategies,
                constant_fill_inputs=constant_inputs,
            )

            st.session_state["cleaning_config"] = config
            st.session_state["cleaning_config_saved"] = True

            st.success("Cleaning Configuration berhasil disimpan.")

        except (TypeError, ValueError) as exc:
            st.session_state["cleaning_config_saved"] = False
            st.error(str(exc))

    config = st.session_state.get("cleaning_config")

    if isinstance(config, CleaningConfig):
        st.divider()
        st.markdown("#### Saved configuration")
        st.caption("Ringkasan pengaturan Data Cleaning yang akan digunakan.")

        summary_rows = [
            {
                "Pengaturan": "Trim whitespace",
                "Nilai": (
                    "Aktif"
                    if config.strip_whitespace
                    else "Nonaktif"
                ),
            },
            {
                "Pengaturan": "Normalize column names",
                "Nilai": (
                    "Aktif"
                    if config.normalize_column_names
                    else "Nonaktif"
                ),
            },
            {
                "Pengaturan": "Remove duplicate rows",
                "Nilai": (
                    "Aktif"
                    if config.remove_duplicates
                    else "Nonaktif"
                ),
            },
        ]

        for column, strategy in config.missing_value_strategies.items():
            summary_rows.append(
                {
                    "Pengaturan": f"Missing values: {column}",
                    "Nilai": STRATEGY_LABELS[strategy],
                }
            )

        for column, value in config.missing_value_fill_values.items():
            summary_rows.append(
                {
                    "Pengaturan": f"Custom value: {column}",
                    "Nilai": str(value),
                }
            )

        st.dataframe(
            pd.DataFrame(summary_rows),
            use_container_width=True,
            hide_index=True,
        )

        impact = estimate_cleaning_impact(dataframe, config)

        impact_col1, impact_col2, impact_col3 = st.columns(3)

        with impact_col1:
            st.metric(
                "Estimasi rows yang dihapus",
                f"{impact['rows_removed_by_missing_values']:,}",
            )

        with impact_col2:
            st.metric(
                "Columns yang dipilih untuk dihapus",
                f"{impact['columns_removed_by_missing_values']:,}",
            )

        with impact_col3:
            st.metric(
                "Duplicate rows terdeteksi",
                f"{impact['duplicate_rows_before_cleaning']:,}",
            )

        if (
            impact["rows_removed_by_missing_values"]
            or impact["columns_removed_by_missing_values"]
            or config.remove_duplicates
        ):
            st.warning(
                "Beberapa operasi yang dipilih dapat menghapus rows atau columns "
                "dari processed working copy. Dataset asli tetap tidak berubah."
            )

    else:
        st.info(
            "Atur opsi Data Cleaning di atas, lalu pilih "
            "Save Cleaning Configuration."
        )
