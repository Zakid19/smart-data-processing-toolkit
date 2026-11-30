"""Streamlit interface for executing the processing pipeline."""

import streamlit as st

from src.core.models import (
    CleaningConfig,
    ProcessingResult,
    TransformationConfig,
    ValidationConfig,
)
from src.application import DatasetApplicationService
from src.utils.exceptions import ProcessingError
from src.utils.logger import logger
from ui.processing_config import (
    build_processing_config,
    build_processing_signature,
)
from ui.results_view import render_processing_results
from ui.session_state import (
    clear_processing_result,
    get_current_processing_result,
    is_processing_result_current,
    store_processing_result,
)


def _get_saved_configuration(
    key: str,
    expected_type: type,
    default,
):
    """Return a saved configuration or its safe default."""

    value = st.session_state.get(key)

    if isinstance(value, expected_type):
        return value

    return default


def render_processing_execution(dataframe) -> None:
    """Render processing controls and execute the complete pipeline."""

    st.subheader("Processing Execution")

    st.caption(
        "Review the saved configurations and run the complete processing "
        "pipeline. The uploaded source dataset is kept unchanged."
    )

    cleaning_config = _get_saved_configuration(
        "cleaning_config",
        CleaningConfig,
        CleaningConfig(),
    )

    validation_config = _get_saved_configuration(
        "validation_config",
        ValidationConfig,
        ValidationConfig(),
    )

    transformation_config = _get_saved_configuration(
        "transformation_config",
        TransformationConfig,
        TransformationConfig(),
    )

    try:
        processing_config = build_processing_config(
            cleaning=cleaning_config,
            validation=validation_config,
            transformation=transformation_config,
        )

    except (TypeError, ValueError) as exc:
        st.error(
            f"Unable to assemble processing configuration: {exc}"
        )
        return

    dataset_signature = st.session_state.get(
        "dataset_signature",
        "",
    )

    try:
        current_signature = build_processing_signature(
            dataset_signature,
            processing_config,
        )

    except (TypeError, ValueError) as exc:
        st.error(
            "Unable to identify the current processing configuration: "
            f"{exc}"
        )
        return

    st.markdown("#### Configuration overview")

    config_col1, config_col2, config_col3 = st.columns(3)

    with config_col1:
        st.metric(
            "Cleaning rules",
            sum(
                [
                    bool(cleaning_config.strip_whitespace),
                    bool(cleaning_config.normalize_column_names),
                    bool(cleaning_config.remove_duplicates),
                ]
            )
            + len(cleaning_config.missing_value_strategies),
        )

    with config_col2:
        validation_rule_count = (
            len(validation_config.required_columns)
            + len(validation_config.not_null_columns)
            + len(validation_config.data_types)
            + len(validation_config.email_columns)
            + len(validation_config.numeric_min)
            + len(validation_config.numeric_max)
            + len(validation_config.allowed_values)
            + len(validation_config.date_formats)
        )

        st.metric(
            "Validation rules",
            validation_rule_count,
        )

    with config_col3:
        transformation_rule_count = (
            len(transformation_config.dtype_conversions)
            + len(transformation_config.category_mappings)
            + len(transformation_config.date_formats)
            + len(transformation_config.numeric_rounding)
            + len(transformation_config.numeric_multipliers)
            + len(transformation_config.rename_columns)
            + len(transformation_config.drop_columns)
        )

        st.metric(
            "Transformation rules",
            transformation_rule_count,
        )

    with st.expander("Review processing configuration"):
        st.markdown("**Cleaning configuration**")

        st.json(
            {
                "strip_whitespace": cleaning_config.strip_whitespace,
                "normalize_column_names": (
                    cleaning_config.normalize_column_names
                ),
                "remove_duplicates": cleaning_config.remove_duplicates,
                "missing_value_strategies": (
                    cleaning_config.missing_value_strategies
                ),
                "missing_value_fill_values": (
                    cleaning_config.missing_value_fill_values
                ),
            },
            expanded=False,
        )

        st.markdown("**Validation configuration**")

        st.json(
            {
                "required_columns": validation_config.required_columns,
                "not_null_columns": validation_config.not_null_columns,
                "data_types": validation_config.data_types,
                "email_columns": validation_config.email_columns,
                "numeric_min": validation_config.numeric_min,
                "numeric_max": validation_config.numeric_max,
                "allowed_values": validation_config.allowed_values,
                "date_formats": validation_config.date_formats,
            },
            expanded=False,
        )

        st.markdown("**Transformation configuration**")

        st.json(
            {
                "dtype_conversions": (
                    transformation_config.dtype_conversions
                ),
                "category_mappings": (
                    transformation_config.category_mappings
                ),
                "date_formats": transformation_config.date_formats,
                "numeric_rounding": (
                    transformation_config.numeric_rounding
                ),
                "numeric_multipliers": (
                    transformation_config.numeric_multipliers
                ),
                "rename_columns": (
                    transformation_config.rename_columns
                ),
                "drop_columns": transformation_config.drop_columns,
            },
            expanded=False,
        )

    previous_result = st.session_state.get("processing_result")

    if (
        isinstance(previous_result, ProcessingResult)
        and not is_processing_result_current(
            st.session_state,
            current_signature,
        )
    ):
        st.warning(
            "The dataset or processing configuration has changed since "
            "the last run. The previous result is stale. Run processing "
            "again before reviewing or exporting results."
        )

    if st.button(
        "Run Processing Pipeline",
        type="primary",
        use_container_width=True,
        key="run_processing_pipeline",
    ):
        try:
            source_snapshot = dataframe.copy(deep=True)
            processor_input = dataframe.copy(deep=True)

            with st.spinner(
                "Processing dataset. Please wait..."
            ):
                result = DatasetApplicationService().process_dataset(
                    processor_input,
                    processing_config,
                )

            if not dataframe.equals(source_snapshot):
                raise ProcessingError(
                    "The uploaded source dataset changed during processing."
                )

            if not isinstance(result, ProcessingResult):
                raise ProcessingError(
                    "The processing engine returned an unexpected result type."
                )

            if result.processing_status != "completed":
                raise ProcessingError(
                    "The processing pipeline did not complete successfully.",
                    details=f"Status: {result.processing_status}",
                )

            store_processing_result(
                st.session_state,
                result,
                current_signature,
                processing_config,
            )

            logger.info(
                "Processing pipeline completed from Streamlit UI."
            )

            st.success(
                "Dataset processing completed successfully."
            )

            rows_col, valid_col, invalid_col = st.columns(3)

            with rows_col:
                st.metric(
                    "Processed rows",
                    len(result.processed_dataframe),
                )

            with valid_col:
                st.metric(
                    "Valid rows",
                    len(result.valid_dataframe),
                )

            with invalid_col:
                st.metric(
                    "Invalid rows",
                    len(result.invalid_dataframe),
                )

            st.info(
                "Review the processing results, data quality report, "
                "and export options below."
            )

        except ProcessingError as exc:
            clear_processing_result(st.session_state)
            st.error(exc.message)

        except Exception:
            logger.exception(
                "Unexpected error during Streamlit processing execution."
            )

            clear_processing_result(st.session_state)

            st.error(
                "An unexpected error occurred during processing. "
                "Check the application logs for details."
            )

    result = get_current_processing_result(
        st.session_state,
        current_signature,
    )

    if result is not None:
        st.divider()

        st.markdown("#### Latest processing status")

        st.success(
            f"Latest run status: {result.processing_status}."
        )

        render_processing_results(
            result,
            current_signature,
        )
