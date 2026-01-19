"""Shared exceptions for services."""


class DateParseError(Exception):
    """Raised when a date string cannot be parsed."""

    pass


class CredentialsError(Exception):
    """Raised when credentials are invalid or cannot be decrypted."""

    pass


class ServiceError(Exception):
    """Raised when an external service call fails."""

    pass
