"""Custom application exceptions."""


class ApplicationError(Exception):
    """Base exception for application-related errors."""

    def __init__(
        self,
        message: str,
        details: str | None = None,
    ) -> None:
        self.message = message
        self.details = details

        super().__init__(message)


class ConfigurationError(ApplicationError):
    """Raised when application configuration is invalid."""


class FileImportError(ApplicationError):
    """Raised when dataset import fails."""


class ProfilingError(ApplicationError):
    """Raised when dataset profiling fails."""


class CleaningError(ApplicationError):
    """Raised when data cleaning fails."""


class ValidationError(ApplicationError):
    """Raised when data validation configuration or execution fails."""


class TransformationError(ApplicationError):
    """Raised when data transformation fails."""


class ExportError(ApplicationError):
    """Raised when dataset export fails."""


class ProcessingError(ApplicationError):
    """Raised when the processing pipeline fails."""
