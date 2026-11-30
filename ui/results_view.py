"""Streamlit interface for processing results, quality reporting, and export."""

import pandas as pd
import streamlit as st

from src.core.models import ProcessingResult
from src.application import DatasetApplicationService
from src.utils.exceptions import ApplicationError
from src.utils.logger import logger
from ui.session_state import is_processing_result_current
from ui.result_helpers import (
    build_result_datasets,
    build_result_overview,
    build_validation_errors_dataframe,
)


def _render_summary_metrics(result: ProcessingResult) -> None:
    """Render high-level processing metrics."""

    overview = build_result_overview(result)
    columns = st.columns(4)

    metrics = (
        ("Processed records", overview["processed_records"]),
        ("Valid records", overview["valid_records"]),
        ("Invalid records", overview["invalid_records"]),
        ("Validation errors", overview["validation_errors"]),
    )

    for column, (label, value) in zip(columns, metrics):
        with column:
            st.metric(label, f"{value:,}")


def _render_quality_report(result: ProcessingResult) -> None:
    """Render the pipeline's existing structured quality report."""

    report = result.quality_report or {}

    before = report.get("dataset_before", {})
    after = report.get("dataset_after", {})
    changes = report.get("data_changes", {})
    statistics = report.get("quality_statistics", {})

    st.markdown("#### Data quality: before and after")
    st.caption(
        "Bandingkan kondisi dataset sebelum dan sesudah seluruh processing selesai."
    )

    comparison = st.columns(2)

    with comparison[0]:
        with st.container(border=True):
            st.markdown("**Before processing**")

            metric1, metric2 = st.columns(2)

            with metric1:
                st.metric(
                    "Rows",
                    f"{before.get('rows', 0):,}",
                )

            with metric2:
                st.metric(
                    "Columns",
                    f"{before.get('columns', 0):,}",
                )

            metric3, metric4 = st.columns(2)

            with metric3:
                st.metric(
                    "Missing values",
                    f"{before.get('missing_values', 0):,}",
                )

            with metric4:
                st.metric(
                    "Duplicate rows",
                    f"{before.get('duplicate_rows', 0):,}",
                )

            st.caption(
                f"Missing percentage: "
                f"{statistics.get('missing_percentage_before', 0)}%"
            )

    with comparison[1]:
        with st.container(border=True):
            st.markdown("**After processing**")

            metric1, metric2 = st.columns(2)

            with metric1:
                st.metric(
                    "Rows",
                    f"{after.get('rows', 0):,}",
                )

            with metric2:
                st.metric(
                    "Columns",
                    f"{after.get('columns', 0):,}",
                )

            metric3, metric4 = st.columns(2)

            with metric3:
                st.metric(
                    "Missing values",
                    f"{after.get('missing_values', 0):,}",
                )

            with metric4:
                st.metric(
                    "Duplicate rows",
                    f"{after.get('duplicate_rows', 0):,}",
                )

            st.caption(
                f"Missing percentage: "
                f"{statistics.get('missing_percentage_after', 0)}%"
            )

    with st.expander("Detailed data changes"):
        st.caption(
            "Rincian perubahan yang tercatat selama processing."
        )

        st.json(
            changes,
            expanded=True,
        )

    with st.expander("Complete quality report"):
        st.caption(
            "Data Quality Report dalam struktur lengkap."
        )

        st.json(
            report,
            expanded=False,
        )


def _render_operation_summaries(result: ProcessingResult) -> None:
    """Render cleaning, validation, and transformation summaries."""

    st.markdown("#### Processing operation summaries")
    st.caption(
        "Buka setiap bagian untuk melihat detail hasil dari masing-masing tahap."
    )

    with st.expander("Cleaning summary"):
        summary = result.cleaning_summary

        if summary is None:
            st.info(
                "Cleaning summary belum tersedia."
            )

        else:
            st.json(
                vars(summary),
                expanded=True,
            )

    with st.expander("Initial validation"):
        validation = result.initial_validation_result

        if validation is None:
            st.info(
                "Initial Validation result belum tersedia."
            )

        else:
            st.json(
                validation.summary,
                expanded=True,
            )

            if validation.errors:
                st.caption(
                    "Daftar temuan pada Initial Validation."
                )

                st.dataframe(
                    pd.DataFrame(validation.errors),
                    use_container_width=True,
                    hide_index=True,
                )

    with st.expander("Transformation summary"):
        summary = result.transformation_summary

        if summary is None:
            st.info(
                "Transformation summary belum tersedia."
            )

        else:
            st.json(
                vars(summary),
                expanded=True,
            )

    with st.expander("Final validation"):
        validation = result.final_validation_result

        if validation is None:
            st.info(
                "Final Validation result belum tersedia."
            )

        else:
            st.json(
                validation.summary,
                expanded=True,
            )


def _render_dataset_preview(result: ProcessingResult) -> None:
    """Render processed, valid, and invalid record previews."""

    datasets = build_result_datasets(result)

    st.markdown("#### Dataset previews")
    st.caption(
        "Pilih jenis dataset untuk melihat preview hasil processing. "
        "Seluruh records tetap tersedia melalui Export."
    )

    tabs = st.tabs(
        [
            "Processed records",
            "Valid records",
            "Invalid records",
        ]
    )

    labels = (
        "processed",
        "valid",
        "invalid",
    )

    for tab, name in zip(tabs, labels):
        with tab:
            dataframe = datasets[name]

            st.caption(
                f"{len(dataframe):,} records · "
                f"{len(dataframe.columns):,} columns"
            )

            if dataframe.empty:
                st.info(
                    "Tidak ada records pada dataset ini."
                )

            else:
                st.dataframe(
                    dataframe.head(100),
                    use_container_width=True,
                    hide_index=True,
                )

                if len(dataframe) > 100:
                    st.caption(
                        "Preview menampilkan 100 records pertama. Gunakan Export "
                        "untuk mengakses seluruh dataset."
                    )

    errors = build_validation_errors_dataframe(result)

    with st.expander("Final validation error details"):
        if errors.empty:
            st.success(
                "Tidak ada Final Validation errors yang tercatat."
            )

        else:
            st.caption(
                f"Ditemukan {len(errors):,} validation issues."
            )

            st.dataframe(
                errors,
                use_container_width=True,
                hide_index=True,
            )


def _render_exports(result: ProcessingResult) -> None:
    """Render CSV and XLSX downloads for each result dataset."""

    st.markdown("#### Export datasets")
    st.caption(
        "Download berisi seluruh records pada dataset, bukan hanya baris yang "
        "ditampilkan di preview. Pilih format CSV atau XLSX."
    )

    datasets = build_result_datasets(result)

    labels = {
        "processed": "Processed dataset",
        "valid": "Valid records",
        "invalid": "Invalid records",
    }

    for dataset_key, dataframe in datasets.items():
        with st.container(border=True):
            st.markdown(
                f"**{labels[dataset_key]}**"
            )

            st.caption(
                f"{len(dataframe):,} records · "
                f"{len(dataframe.columns):,} columns"
            )

            csv_column, xlsx_column = st.columns(2)

            for column, file_format in (
                (csv_column, "csv"),
                (xlsx_column, "xlsx"),
            ):
                filename = f"{dataset_key}_dataset.{file_format}"

                mime_type = (
                    "text/csv"
                    if file_format == "csv"
                    else (
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    )
                )

                try:
                    content = DatasetApplicationService().export_dataset(
                        dataframe,
                        file_format,
                    )

                    with column:
                        st.download_button(
                            label=f"Download {file_format.upper()}",
                            data=content,
                            file_name=filename,
                            mime=mime_type,
                            key=f"download_{dataset_key}_{file_format}",
                            use_container_width=True,
                        )

                except ApplicationError as exc:
                    with column:
                        st.error(
                            f"File {filename} tidak dapat disiapkan: "
                            f"{exc.message}"
                        )


def render_processing_results(
    result: ProcessingResult,
    current_signature: str,
) -> None:
    """Render results only when they belong to the current dataset/config."""

    st.divider()
    st.subheader("Processing Results & Quality Report")

    if not is_processing_result_current(
        st.session_state,
        current_signature,
    ):
        st.warning(
            "Hasil processing ini sudah tidak berlaku karena dataset atau "
            "konfigurasi berubah. Jalankan kembali Processing Pipeline "
            "sebelum melihat atau Export hasil."
        )
        return

    if not isinstance(result, ProcessingResult):
        st.error(
            "Format saved processing result tidak valid."
        )
        return

    if result.processing_status != "completed":
        st.warning(
            "Processing Pipeline belum berhasil diselesaikan."
        )
        return

    try:
        _render_summary_metrics(result)
        _render_quality_report(result)
        _render_operation_summaries(result)
        _render_dataset_preview(result)

        st.divider()

        _render_exports(result)

    except ApplicationError as exc:
        st.error(
            f"Processing Results tidak dapat ditampilkan: {exc.message}"
        )

    except (TypeError, ValueError):
        logger.exception(
            "Unexpected error while rendering processing results."
        )

        st.error(
            "Processing Results tidak dapat ditampilkan. "
            "Periksa application logs untuk detail teknis."
        )
