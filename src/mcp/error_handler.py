import logging
import traceback
from typing import Callable, Any, Dict
from functools import wraps
from tenacity import retry, stop_after_attempt, wait_exponential
import asyncio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MCPError(Exception):
    """Base MCP error class"""
    def __init__(self, message: str, error_code: str = "UNKNOWN_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class APIError(MCPError):
    """API-related errors"""
    def __init__(self, message: str):
        super().__init__(message, "API_ERROR")

class ProcessingError(MCPError):
    """Processing-related errors"""
    def __init__(self, message: str):
        super().__init__(message, "PROCESSING_ERROR")

class ValidationError(MCPError):
    """Validation-related errors"""
    def __init__(self, message: str):
        super().__init__(message, "VALIDATION_ERROR")

def handle_mcp_errors(func: Callable) -> Callable:
    """Decorator for centralized error handling"""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except MCPError as e:
            logger.error(f"MCP Error in {func.__name__}: {e.message}")
            return {
                "status": "error",
                "error_code": e.error_code,
                "message": e.message,
                "function": func.__name__
            }
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            return {
                "status": "error",
                "error_code": "INTERNAL_ERROR",
                "message": f"Internal server error: {str(e)}",
                "function": func.__name__
            }
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except MCPError as e:
            logger.error(f"MCP Error in {func.__name__}: {e.message}")
            return {
                "status": "error",
                "error_code": e.error_code,
                "message": e.message,
                "function": func.__name__
            }
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            return {
                "status": "error",
                "error_code": "INTERNAL_ERROR",
                "message": f"Internal server error: {str(e)}",
                "function": func.__name__
            }
    
    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def retry_api_call(func: Callable, *args, **kwargs) -> Any:
    """Retry wrapper for API calls"""
    try:
        return await func(*args, **kwargs)
    except Exception as e:
        logger.warning(f"API call failed, retrying: {str(e)}")
        raise
