
"""Application-level UI workflow tests without requiring a Streamlit server.

These tests exercise page routing, upload caching, and dataset-state lifecycle.
Actual Streamlit widget rendering remains a separate runtime/browser check.
"""

import importlib
import sys
from contextlib import nullcontext
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

from src.core.models import DatasetMetadata


VIEW_MODULES = (
    "ui.cleaning_view",
    "ui.validation_view",
    "ui.transformation_view",
    "ui.processing_view",
    "ui.theme",
    "app",
)


@pytest.fixture
def app_and_streamlit_stub(monkeypatch):
    fake_streamlit = ModuleType("streamlit")
    fake_streamlit.session_state = {}
    fake_streamlit.divider = Mock()
    fake_streamlit.info = Mock()
    fake_streamlit.error = Mock()
    fake_streamlit.subheader = Mock()
    fake_streamlit.caption = Mock()
    fake_streamlit.success = Mock()
    fake_streamlit.metric = Mock()
    fake_streamlit.columns = Mock(
        side_effect=lambda count: [
            nullcontext() for _ in range(count)
        ]
    )
    fake_streamlit.file_uploader = Mock(return_value=None)

    monkeypatch.setitem(
        sys.modules,
        "streamlit",
        fake_streamlit,
    )

    for module_name in VIEW_MODULES:
        sys.modules.pop(module_name, None)

    app = importlib.import_module("app")

    yield app, fake_streamlit

    for module_name in VIEW_MODULES:
        sys.modules.pop(module_name, None)


@pytest.mark.parametrize(
    ("selected_page", "renderer_name"),
    [
        ("Overview", "render_overview"),
        ("Dataset Preview", "render_dataset_preview"),
        ("Data Cleaning", "render_cleaning_configuration"),
        ("Data Validation", "render_validation_configuration"),
        ("Data Transformation", "render_transformation_configuration"),
        ("Process Dataset", "render_processing_execution"),
    ],
)
def test_main_routes_to_selected_page(
    app_and_streamlit_stub,
    monkeypatch,
    selected_page,
    renderer_name,
):
    app, fake_streamlit = app_and_streamlit_stub

    dataframe = pd.DataFrame({"name": ["Alice"]})

    metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=1,
        columns=1,
        size_bytes=16,
    )

    renderer = Mock()

    monkeypatch.setattr(
        app,
        "configure_application",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_sidebar",
        Mock(return_value=selected_page),
    )

    monkeypatch.setattr(
        app,
        "render_header",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_upload_section",
        Mock(return_value=(dataframe, metadata)),
    )

    monkeypatch.setattr(
        app,
        renderer_name,
        renderer,
    )

    app.main()

    renderer.assert_called_once()
    assert fake_streamlit.error.call_count == 0

    if renderer_name == "render_dataset_preview":
        renderer.assert_called_once_with(
            dataframe,
            metadata,
        )

    elif renderer_name in {
        "render_cleaning_configuration",
        "render_validation_configuration",
        "render_transformation_configuration",
        "render_processing_execution",
    }:
        renderer.assert_called_once_with(dataframe)


def test_main_shows_upload_guidance_when_no_dataset_is_loaded(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, fake_streamlit = app_and_streamlit_stub

    monkeypatch.setattr(
        app,
        "configure_application",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_sidebar",
        Mock(return_value="Data Cleaning"),
    )

    monkeypatch.setattr(
        app,
        "render_header",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_upload_section",
        Mock(return_value=(None, None)),
    )

    app.main()

    fake_streamlit.info.assert_called_once()
    assert fake_streamlit.error.call_count == 0


def test_main_profiles_dataset_only_when_profiling_page_is_selected(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, _ = app_and_streamlit_stub

    dataframe = pd.DataFrame({"name": ["Alice"]})

    metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=1,
        columns=1,
        size_bytes=16,
    )

    profile = {
        "dataset_summary": {
            "total_rows": 1,
        }
    }

    monkeypatch.setattr(
        app,
        "configure_application",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_sidebar",
        Mock(return_value="Data Profiling"),
    )

    monkeypatch.setattr(
        app,
        "render_header",
        Mock(),
    )

    monkeypatch.setattr(
        app,
        "render_upload_section",
        Mock(return_value=(dataframe, metadata)),
    )

    get_profile = Mock(return_value=profile)
    render_profile = Mock()

    monkeypatch.setattr(
        app,
        "get_dataset_profile",
        get_profile,
    )

    monkeypatch.setattr(
        app,
        "render_data_profiling",
        render_profile,
    )

    app.main()

    get_profile.assert_called_once_with(dataframe)
    render_profile.assert_called_once_with(profile)


def test_upload_loader_caches_identical_file_content_and_metadata(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, fake_streamlit = app_and_streamlit_stub

    calls = []

    dataframe = pd.DataFrame({
        "name": ["Alice"],
    })

    metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=1,
        columns=1,
        size_bytes=5,
    )

    class FakeService:
        def load_dataset(self, source, filename):
            calls.append(
                (filename, source.getvalue())
            )

            return dataframe, metadata

    monkeypatch.setattr(
        app,
        "DatasetApplicationService",
        FakeService,
    )

    class UploadedFile:
        name = "customers.csv"
        size = 5

        def getvalue(self):
            return b"name\nAlice"

    uploaded = UploadedFile()

    first_dataframe, first_metadata = (
        app.load_uploaded_dataset(uploaded)
    )

    second_dataframe, second_metadata = (
        app.load_uploaded_dataset(uploaded)
    )

    assert len(calls) == 1

    assert first_metadata is second_metadata is metadata

    pd.testing.assert_frame_equal(
        first_dataframe,
        second_dataframe,
    )

    assert fake_streamlit.session_state[
        "dataset_signature"
    ].startswith("customers.csv:")


def test_uploading_replacement_content_invalidates_dataset_dependent_state(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, fake_streamlit = app_and_streamlit_stub

    metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=1,
        columns=1,
        size_bytes=5,
    )

    class FakeService:
        def load_dataset(self, source, filename):
            value = (
                source.getvalue()
                .decode("utf-8")
                .splitlines()[-1]
            )

            return (
                pd.DataFrame({"name": [value]}),
                metadata,
            )

    monkeypatch.setattr(
        app,
        "DatasetApplicationService",
        FakeService,
    )

    class UploadedFile:
        name = "customers.csv"
        size = 5

        def __init__(self, content):
            self.content = content

        def getvalue(self):
            return self.content

    state = fake_streamlit.session_state

    state["cleaning_config"] = object()
    state["processing_result"] = object()
    state["dataset_profile"] = {"old": True}

    first, _ = app.load_uploaded_dataset(
        UploadedFile(b"name\nAlice")
    )

    second, _ = app.load_uploaded_dataset(
        UploadedFile(b"name\nBobby")
    )

    assert first["name"].tolist() == ["Alice"]
    assert second["name"].tolist() == ["Bobby"]

    assert state["dataset_signature"]
    assert "cleaning_config" not in state
    assert "processing_result" not in state
    assert "dataset_profile" not in state


def test_clearing_dataset_state_removes_dataset_and_processing_state(
    app_and_streamlit_stub,
):
    app, fake_streamlit = app_and_streamlit_stub

    state = fake_streamlit.session_state

    state.update(
        {
            "dataset_signature": "dataset-v1",
            "dataset_dataframe": pd.DataFrame({
                "name": ["Alice"],
            }),
            "cleaning_config": object(),
            "validation_config": object(),
            "transformation_config": object(),
            "processing_result": object(),
            "unrelated_preference": "dark",
        }
    )

    app._clear_dataset_session_state()

    assert "dataset_signature" not in state
    assert "dataset_dataframe" not in state
    assert "cleaning_config" not in state
    assert "validation_config" not in state
    assert "transformation_config" not in state
    assert "processing_result" not in state

    assert state["unrelated_preference"] == "dark"


def test_upload_section_without_file_clears_previous_dataset(
    app_and_streamlit_stub,
):
    app, fake_streamlit = app_and_streamlit_stub

    fake_streamlit.session_state.update(
        {
            "dataset_signature": "previous",
            "dataset_dataframe": pd.DataFrame({
                "name": ["Alice"],
            }),
            "cleaning_config": object(),
            "processing_result": object(),
        }
    )

    dataframe, metadata = app.render_upload_section()

    assert dataframe is None
    assert metadata is None

    assert "dataset_signature" not in fake_streamlit.session_state
    assert "cleaning_config" not in fake_streamlit.session_state
    assert "processing_result" not in fake_streamlit.session_state


def test_upload_section_rejects_oversized_file_and_clears_previous_state(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, fake_streamlit = app_and_streamlit_stub

    class OversizedUpload:
        name = "large.csv"
        size = 100

    fake_streamlit.file_uploader.return_value = OversizedUpload()

    fake_streamlit.session_state["dataset_signature"] = (
        "previous"
    )

    monkeypatch.setattr(
        app,
        "settings",
        SimpleNamespace(
            supported_extensions=("csv", "xlsx"),
            max_upload_size_mb=1,
            get_max_upload_size_bytes=lambda: 10,
        ),
    )

    dataframe, metadata = app.render_upload_section()

    assert dataframe is None
    assert metadata is None

    assert "dataset_signature" not in fake_streamlit.session_state

    fake_streamlit.error.assert_called_once()


def test_upload_section_returns_loaded_dataset_and_shows_success(
    app_and_streamlit_stub,
    monkeypatch,
):
    app, fake_streamlit = app_and_streamlit_stub

    uploaded = type(
        "UploadedFile",
        (),
        {
            "name": "customers.csv",
            "size": 12,
        },
    )()

    dataframe = pd.DataFrame({
        "name": ["Alice"],
    })

    metadata = DatasetMetadata(
        filename="customers.csv",
        file_format="csv",
        rows=1,
        columns=1,
        size_bytes=12,
    )

    fake_streamlit.file_uploader.return_value = uploaded

    monkeypatch.setattr(
        app,
        "settings",
        SimpleNamespace(
            supported_extensions=("csv", "xlsx"),
            max_upload_size_mb=1,
            get_max_upload_size_bytes=lambda: 100,
        ),
    )

    monkeypatch.setattr(
        app,
        "load_uploaded_dataset",
        Mock(return_value=(dataframe, metadata)),
    )

    loaded_dataframe, loaded_metadata = (
        app.render_upload_section()
    )

    pd.testing.assert_frame_equal(
        loaded_dataframe,
        dataframe,
    )

    assert loaded_metadata is metadata

    fake_streamlit.success.assert_called_once()
    assert fake_streamlit.metric.call_count == 3
