"""Application errors. The HTTP layer turns these into the one error envelope."""


class AppError(Exception):
    """Why: routes share one error type so responses cannot leak stack traces."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int,
        details: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or []
