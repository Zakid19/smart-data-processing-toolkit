"""Streamlit entry point for Smart Data Processing Toolkit."""

import hashlib

import streamlit as st

from config.settings import settings
from src.application import DatasetApplicationService
from src.utils.exceptions import ApplicationError
from src.utils.logger import logger
from ui.cleaning_view import render_cleaning_configuration
from ui.data_view import (
    build_column_profile_dataframe,
    build_missing_values_dataframe,
)
from ui.processing_view import render_processing_execution
from ui.session_state import (
    clear_dataset_state,
    get_or_create_dataset_profile,
    get_dataset_state,
    store_dataset_state,
)
from ui.theme import apply_theme
from ui.transformation_view import render_transformation_configuration
from ui.validation_view import render_validation_configuration


def configure_application() -> None:
    """Configure the Streamlit page and runtime directories."""

    settings.ensure_runtime_directories()

    st.set_page_config(
        page_title=settings.app_name,
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    apply_theme()


def render_header() -> None:
    """Render the application header."""

    st.markdown(
        """
        <div class="sdpt-kicker">DATA WORKSPACE · LOCAL-FIRST</div>
        """,
        unsafe_allow_html=True,
    )

    st.title(settings.app_name)

    st.markdown(
        """
        <p class="sdpt-header-note">
            Kelola kualitas dataset dalam satu alur kerja — mulai dari Upload,
            Data Profiling, Data Cleaning, Validation, Transformation,
            hingga Export.
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.divider()


def render_sidebar() -> str:
    """Render the application navigation sidebar."""

    with st.sidebar:
        st.markdown(
            """
            <div class="sdpt-brand-strip">
                <div class="sdpt-brand-mark">S</div>
                <div class="sdpt-brand-copy">
                    <strong>SDPT</strong>
                    <span>Data Processing Toolkit</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()

        selected_page = st.radio(
            "WORKSPACE",
            options=[
                "Overview",
                "Dataset Preview",
                "Data Profiling",
                "Data Cleaning",
                "Data Validation",
                "Data Transformation",
                "Process Dataset",
            ],
            index=0,
        )

        st.divider()

        st.caption(f"Version {settings.app_version}")

        st.caption(
            "Lingkungan pemrosesan lokal · Data tetap di perangkat ini"
        )

    return selected_page


def render_overview() -> None:
    """Render application information and current capabilities."""

    st.subheader("Application Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Application Version",
            value=settings.app_version,
        )

    with col2:
        st.metric(
            label="Supported Formats",
            value=", ".join(
                extension.upper()
                for extension in settings.supported_extensions
            ),
        )

    with col3:
        st.metric(
            label="Maximum Upload Size",
            value=f"{settings.max_upload_size_mb} MB",
        )

    st.markdown(
        """
        Smart Data Processing Toolkit membantu Anda menyiapkan dataset
        agar lebih bersih, konsisten, tervalidasi, dan siap digunakan.
        Seluruh proses berjalan secara lokal melalui satu workflow yang
        terstruktur.
        """
    )

    st.info(
        "Gunakan menu di samping untuk melihat dataset, memeriksa kualitas data, "
        "mengatur Data Cleaning, Validation, dan Transformation, menjalankan "
        "Processing Pipeline, serta mengunduh hasil dalam format CSV atau XLSX."
    )


def _get_upload_signature(uploaded_file) -> str:
    """Create a content-based signature for the uploaded file."""

    content = uploaded_file.getvalue()
    digest = hashlib.sha256(content).hexdigest()

    return f"{uploaded_file.name}:{uploaded_file.size}:{digest}"


def _clear_dataset_session_state() -> None:
    """Clear the active dataset and all state derived from it."""

    clear_dataset_state(st.session_state)


def load_uploaded_dataset(uploaded_file):
    """Load an uploaded dataset once and cache it in the session."""

    signature = _get_upload_signature(uploaded_file)

    dataset_state = get_dataset_state(st.session_state)

    if (
        st.session_state.get("dataset_signature") != signature
        or dataset_state is None
    ):
        clear_dataset_state(st.session_state)

        dataframe, metadata = DatasetApplicationService().load_dataset(
            source=uploaded_file,
            filename=uploaded_file.name,
        )

        store_dataset_state(
            st.session_state,
            dataframe,
            metadata,
            signature,
        )

        dataset_state = get_dataset_state(st.session_state)

    if dataset_state is None:
        raise ApplicationError(
            "The uploaded dataset could not be restored from session state."
        )

    return dataset_state


def render_upload_section():
    """Render upload controls and return the loaded dataset if available."""

    st.subheader("Dataset Upload")

    st.caption(
        "Upload file CSV atau XLSX untuk mulai memeriksa dan memproses dataset. "
        "File asli tidak akan diubah selama proses berlangsung."
    )

    uploaded_file = st.file_uploader(
        label="Upload Dataset",
        type=list(settings.supported_extensions),
        accept_multiple_files=False,
        help=(
            f"Format yang didukung: CSV dan XLSX. "
            f"Ukuran maksimum file: {settings.max_upload_size_mb} MB."
        ),
    )

    if uploaded_file is None:
        _clear_dataset_session_state()
        return None, None

    if uploaded_file.size > settings.get_max_upload_size_bytes():
        _clear_dataset_session_state()

        st.error(
            f"Ukuran file melebihi batas Upload sebesar "
            f"{settings.max_upload_size_mb} MB. Pilih file yang lebih kecil."
        )

        return None, None

    try:
        dataframe, metadata = load_uploaded_dataset(uploaded_file)

    except ApplicationError as exc:
        st.error(exc.message)
        return None, None

    except Exception:
        logger.exception(
            "Unexpected dataset upload error."
        )

        st.error(
            "Terjadi kendala saat memuat dataset. Periksa file dan coba kembali. "
            "Jika masalah berlanjut, periksa application logs."
        )

        return None, None

    st.success(
        "Dataset berhasil di-upload dan siap digunakan."
    )

    file_col, size_col, format_col = st.columns(3)

    with file_col:
        st.metric(
            "File name",
            metadata.filename,
        )

    with size_col:
        st.metric(
            "File size",
            f"{metadata.size_bytes / (1024 * 1024):.2f} MB",
        )

    with format_col:
        st.metric(
            "File format",
            metadata.file_format.upper(),
        )

    return dataframe, metadata


def get_dataset_profile(dataframe):
    """Generate and cache the initial profile for the active dataset."""

    signature = st.session_state.get(
        "dataset_signature",
        "",
    )

    return get_or_create_dataset_profile(
        st.session_state,
        signature,
        lambda: DatasetApplicationService().profile_dataset(dataframe),
    )


def render_dataset_preview(
    dataframe,
    metadata,
) -> None:
    """Render dataset dimensions, a row preview, and column data types."""

    st.subheader("Dataset Preview")

    st.markdown(
        '<p class="sdpt-section-note">'
        "Tinjau struktur dan contoh baris dataset sebelum melanjutkan "
        "ke Data Profiling atau konfigurasi processing."
        "</p>",
        unsafe_allow_html=True,
    )

    metric_col1, metric_col2, metric_col3 = st.columns(3)

    with metric_col1:
        st.metric(
            "Total Rows",
            f"{metadata.rows:,}",
        )

    with metric_col2:
        st.metric(
            "Total Columns",
            f"{metadata.columns:,}",
        )

    with metric_col3:
        st.metric(
            "Preview Rows",
            f"{min(settings.preview_rows, len(dataframe)):,}",
        )

    st.markdown("**Data Preview**")

    st.caption(
        "Menampilkan sebagian baris pertama dari dataset yang di-upload."
    )

    st.dataframe(
        dataframe.head(settings.preview_rows),
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("Column Data Types"):
        import pandas as pd

        dtype_dataframe = pd.DataFrame(
            {
                "Column": [
                    str(column)
                    for column in dataframe.columns
                ],
                "Data Type": [
                    str(dataframe[column].dtype)
                    for column in dataframe.columns
                ],
            }
        )

        st.dataframe(
            dtype_dataframe,
            use_container_width=True,
            hide_index=True,
        )


def render_data_profiling(profile: dict) -> None:
    """Render the initial data profiling dashboard."""

    st.subheader("Initial Data Profiling")

    st.markdown(
        '<p class="sdpt-section-note">'
        "Ringkasan awal untuk memahami struktur, kelengkapan, dan kondisi "
        "dataset sebelum Data Cleaning dilakukan."
        "</p>",
        unsafe_allow_html=True,
    )

    summary = profile.get(
        "dataset_summary",
        {},
    )

    metric_groups = [
        ("Rows", summary.get("total_rows", 0)),
        ("Columns", summary.get("total_columns", 0)),
        ("Missing Values", summary.get("total_missing_values", 0)),
        ("Duplicate Rows", summary.get("duplicate_rows", 0)),
    ]

    metric_columns = st.columns(4)

    for container, (label, value) in zip(
        metric_columns,
        metric_groups,
    ):
        with container:
            st.metric(
                label,
                f"{value:,}",
            )

    quality_col1, quality_col2 = st.columns(2)

    with quality_col1:
        st.metric(
            "Missing Value Percentage",
            f"{summary.get('missing_percentage', 0):.2f}%",
        )

    with quality_col2:
        st.metric(
            "Duplicate Row Percentage",
            f"{summary.get('duplicate_percentage', 0):.2f}%",
        )

    st.markdown("**Column Profile**")

    column_profile = build_column_profile_dataframe(profile)

    if column_profile.empty:
        st.info(
            "Informasi Column Profile belum tersedia untuk dataset ini."
        )

    else:
        st.dataframe(
            column_profile,
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("**Missing Values by Column**")

    missing_values = build_missing_values_dataframe(profile)

    if missing_values.empty:
        st.info(
            "Informasi Missing Values belum tersedia untuk dataset ini."
        )

    else:
        st.dataframe(
            missing_values,
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("Descriptive Statistics"):
        st.json(
            profile.get("descriptive_statistics", {}),
            expanded=False,
        )


def main() -> None:
    """Run the Streamlit application."""

    configure_application()

    logger.info("Application started.")

    try:
        selected_page = render_sidebar()

        render_header()

        dataframe, metadata = render_upload_section()

        if dataframe is None or metadata is None:
            if selected_page == "Overview":
                st.divider()
                render_overview()

            else:
                st.info(
                    "Silakan Upload dataset terlebih dahulu "
                    "untuk membuka bagian ini."
                )

            return

        if selected_page == "Overview":
            st.divider()
            render_overview()

        elif selected_page == "Dataset Preview":
            st.divider()
            render_dataset_preview(dataframe, metadata)

        elif selected_page == "Data Profiling":
            st.divider()

            try:
                profile = get_dataset_profile(dataframe)
                render_data_profiling(profile)

            except ApplicationError as exc:
                st.error(exc.message)

        elif selected_page == "Data Cleaning":
            st.divider()
            render_cleaning_configuration(dataframe)

        elif selected_page == "Data Validation":
            st.divider()
            render_validation_configuration(dataframe)

        elif selected_page == "Data Transformation":
            st.divider()
            render_transformation_configuration(dataframe)

        elif selected_page == "Process Dataset":
            st.divider()
            render_processing_execution(dataframe)

    except Exception:
        logger.exception(
            "An unexpected application error occurred."
        )

        st.error(
            "Terjadi kendala pada aplikasi. Silakan coba kembali "
            "atau periksa application logs."
        )


if __name__ == "__main__":
    main()
