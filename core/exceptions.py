from rest_framework.views import exception_handler

def standardized_exception_handler(exc, context):
    # Start with DRF's standard exception response.
    response = exception_handler(exc, context)
    if response is None:
        return None

    # Use the exception's code and string detail when available.
    code = getattr(exc, "default_code", "error")
    detail = getattr(exc, "detail", None)
    message = (
        str(detail)
        if isinstance(detail, str)
        else "Request could not be completed."
    )
    # Wrap the original response payload in the API's standard error structure.
    response.data = {
        "error": {
            "code": str(code),
            "message": message,
            "details": response.data,
        }
    }
    return response
