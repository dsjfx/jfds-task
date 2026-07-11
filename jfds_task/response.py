from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Optional, TypeVar, Generic

T = TypeVar('T')

class ApiResponse(BaseModel, Generic[T]):
    """
    defines a consistent API response structure for all endpoints.
    Attributes:
        code (int): Business status code, 200 indicates success.
        success (bool): Indicates whether the operation was successful.
        data (Optional[T]): The response payload, can be any type or None.
        msg (str): A message providing additional context about the response.
    Example:
        {
            "code": 200,
            "success": true,
            "data": {"id": 1, "name": "Example"}, 
            "msg": "Operation successful"
        }
    """
    code: int = Field(..., description="status code, 200 indicates success")
    success: bool = Field(..., description="indicates whether the operation was successful")
    data: Optional[T] = Field(None, description="response data")
    msg: str = Field(..., description="additional context about the response")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "code": 200,
                "success": True,
                "data": {"id": 1, "name": "示例"},
                "msg": "操作成功"
            }
        }
    )

class ResponseBuilder:
    """
    Response Builder provides static methods to create standardized API responses.
    It ensures that all API responses follow a consistent structure, making it 
    easier for clients to handle responses.
    Methods:
        success(data: Any = None, msg: str = "Operation successful") -> ApiResponse
            Returns a successful response with optional data and message.
        error(msg: str = "Operation failed", code: int = 400, data: Any = None) -> ApiResponse
            Returns an error response with a customizable message, status code, and 
            optional data.
        not_found(msg: str = "Resource not found") -> ApiResponse
            Returns a 404 Not Found response with a customizable message.
        unauthorized(msg: str = "Unauthorized") -> ApiResponse
            Returns a 401 Unauthorized response with a customizable message.
        forbidden(msg: str = "Forbidden") -> ApiResponse
            Returns a 403 Forbidden response with a customizable message.
        validation_error(msg: str = "Validation failed") -> ApiResponse
            Returns a 422 Unprocessable Entity response with a customizable message.
    This class is designed to be used as a utility for generating API responses, 
    ensuring a consistent format across the application.
    """
    
    @staticmethod
    def success(data: Any = None, msg: str = "Operation successful") -> ApiResponse:
        """
        success response
        Args:
            data (Any): The payload of the response, can be any type or None.
            msg (str): A message providing additional context about the response.
        Returns:
            ApiResponse: A standardized API response indicating success.
        """
        return ApiResponse(
            code=200,
            success=True,
            data=data,
            msg=msg
        )
    
    @staticmethod
    def error(msg: str = "Operation failed", code: int = 400, data: Any = None) -> ApiResponse:
        """
        error response
        Args:
            msg (str): A message providing additional context about the response.
            code (int): The status code for the error response.
            data (Any): The payload of the response, can be any type or None.
        Returns:
            ApiResponse: A standardized API response indicating an error.
        """
        return ApiResponse(
            code=code,
            success=False,
            data=data,
            msg=msg
        )
    
    @staticmethod
    def not_found(msg: str = "Resource not found") -> ApiResponse:
        """
        404 response
        Args:
            msg (str): A message providing additional context about the response.
        Returns:
            ApiResponse: A standardized API response indicating a not found error.
        """
        return ApiResponse(
            code=404,
            success=False,
            data=None,
            msg=msg
        )
    
    @staticmethod
    def unauthorized(msg: str = "Unauthorized") -> ApiResponse:
        """
        401 response
        Args:
            msg (str): A message providing additional context about the response.
        Returns:
            ApiResponse: A standardized API response indicating an unauthorized error.
        """
        return ApiResponse(
            code=401,
            success=False,
            data=None,
            msg=msg
        )
    
    @staticmethod
    def forbidden(msg: str = "Forbidden") -> ApiResponse:
        """
        403 response
        Args:
            msg (str): A message providing additional context about the response.
        Returns:
            ApiResponse: A standardized API response indicating a forbidden error.
        """
        return ApiResponse(
            code=403,
            success=False,
            data=None,
            msg=msg
        )
    
    @staticmethod
    def validation_error(msg: str = "Validation failed") -> ApiResponse:
        """
        422 response
        Args:
            msg (str): A message providing additional context about the response.
        Returns:
            ApiResponse: A standardized API response indicating a validation error.
        """
        return ApiResponse(
            code=422,
            success=False,
            data=None,
            msg=msg
        )

def success(data: Any = None, msg: str = "Operation successful") -> ApiResponse:
    """
    A convenient function to create a successful API response.
    """
    return ResponseBuilder.success(data, msg)

def error(msg: str = "Operation failed", code: int = 400, data: Any = None) -> ApiResponse:
    """
    A convenient function to create an error API response.
    """
    return ResponseBuilder.error(msg, code, data)