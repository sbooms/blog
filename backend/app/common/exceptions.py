class AppException(Exception):
    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AuthenticationError(AppException):
    def __init__(self, message: str = "Invalid credentials", code: str = "AUTH_001"):
        super().__init__(code=code, message=message, status_code=401)


class AuthorizationError(AppException):
    def __init__(self, message: str = "Forbidden", code: str = "AUTH_002"):
        super().__init__(code=code, message=message, status_code=403)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", code: str = "RES_001"):
        super().__init__(code=code, message=message, status_code=404)


class ValidationError(AppException):
    def __init__(self, message: str = "Validation error", code: str = "VAL_001"):
        super().__init__(code=code, message=message, status_code=422)


class RateLimitError(AppException):
    def __init__(self, message: str = "Too many requests", code: str = "RATE_001"):
        super().__init__(code=code, message=message, status_code=429)


class ExternalServiceError(AppException):
    def __init__(self, message: str = "External service error", code: str = "EXT_001"):
        super().__init__(code=code, message=message, status_code=502)
