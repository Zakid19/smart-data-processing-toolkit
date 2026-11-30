"""Pure helpers for assembling and identifying processing configurations."""

import hashlib
import json
from dataclasses import asdict

from src.core.models import (
    CleaningConfig,
    ProcessingConfig,
    TransformationConfig,
    ValidationConfig,
)


def build_processing_config(
    cleaning: CleaningConfig | None = None,
    validation: ValidationConfig | None = None,
    transformation: TransformationConfig | None = None,
) -> ProcessingConfig:
    """Build a complete ProcessingConfig with safe defaults."""

    cleaning = cleaning if cleaning is not None else CleaningConfig()
    validation = validation if validation is not None else ValidationConfig()
    transformation = (
        transformation
        if transformation is not None
        else TransformationConfig()
    )

    if not isinstance(cleaning, CleaningConfig):
        raise TypeError("Cleaning configuration has an invalid type.")

    if not isinstance(validation, ValidationConfig):
        raise TypeError("Validation configuration has an invalid type.")

    if not isinstance(transformation, TransformationConfig):
        raise TypeError("Transformation configuration has an invalid type.")

    return ProcessingConfig(
        cleaning=cleaning,
        validation=validation,
        transformation=transformation,
    )


def build_processing_signature(
    dataset_signature: str,
    config: ProcessingConfig,
) -> str:
    """Create a deterministic signature for dataset/configuration pairing."""

    if not isinstance(config, ProcessingConfig):
        raise TypeError("config must be a ProcessingConfig instance.")

    payload = {
        "dataset_signature": str(dataset_signature),
        "processing_config": asdict(config),
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()
