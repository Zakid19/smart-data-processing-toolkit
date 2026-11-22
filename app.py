import logging

import streamlit as st

from config.settings import settings
from src.utils.logger import logger


def configure_application() -> None:
    """Initialize application configuration."""

    settings.ensure_runtime_directories()

    st.set_page_config(
        page_title=settings.app_name,
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def render_header() -> None:
    """Render the application header."""

    st.title("Smart Data Processing Toolkit")

    st.markdown(
        """
        A modular Python-based application for
        dataset profiling, cleaning, validation,
        transformation, and export.
        """
    )

    st.divider()


def render_overview() -> None:
    """Render the application overview."""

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
            value=len(settings.supported_extensions),
        )

    with col3:
        st.metric(
            label="Maximum Upload Size",
            value=f"{settings.max_upload_size_mb} MB",
        )


def render_upload_section() -> None:
    """Render the initial dataset upload interface."""

    st.subheader("Dataset Upload")

    st.caption(
        "Upload a CSV or XLSX dataset to begin."
    )

    uploaded_file = st.file_uploader(
        label="Choose a dataset",
        type=list(settings.supported_extensions),
        accept_multiple_files=False,
        help=(
            "Supported formats: CSV and XLSX. "
            "Actual dataset processing will be "
            "implemented in subsequent phases."
        ),
    )

    if uploaded_file is not None:
        file_size_mb = uploaded_file.size / (1024 * 1024)

        st.info(
            "File selected successfully. "
            "Dataset processing is not yet enabled."
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**File name**")
            st.write(uploaded_file.name)

        with col2:
            st.write("**File size**")
            st.write(f"{file_size_mb:.2f} MB")

        with col3:
            st.write("**File format**")
            st.write(uploaded_file.name.rsplit(".", 1)[-1].upper())

        if uploaded_file.size > settings.get_max_upload_size_bytes():
            st.error(
                "The selected file exceeds the configured "
                f"{settings.max_upload_size_mb} MB limit."
            )


def render_sidebar() -> None:
    """Render the initial sidebar."""

    with st.sidebar:
        st.title("SDPT")

        st.caption("Smart Data Processing Toolkit")

        st.divider()

        st.markdown("### Application")

        st.write("Dataset Upload")

        st.write("Data Profiling")

        st.write("Data Cleaning")

        st.write("Data Validation")

        st.write("Data Transformation")

        st.write("Processing Results")

        st.divider()

        st.caption(
            f"Version {settings.app_version}"
        )

        st.caption("Local Development Environment")


def main() -> None:
    """Run the Streamlit application."""

    configure_application()

    logger.info("Application started.")

    try:
        render_sidebar()

        render_header()

        render_overview()

        st.divider()

        render_upload_section()

        st.divider()

        st.subheader("Development Status")

        st.info(
            "The application foundation is initialized. "
            "Core data processing modules will be "
            "implemented in Phase 3."
        )

    except Exception:
        logger.exception(
            "An unexpected application error occurred."
        )

        st.error(
            "An unexpected error occurred while "
            "running the application. "
            "Check the application logs for details."
        )


if __name__ == "__main__":
    main()
