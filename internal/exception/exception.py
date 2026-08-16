from dataclasses import field
from typing import Any

from pkg.response import HttpCode


class CustomException(Exception):
    """基础自定义异常信息类"""
    code: HttpCode = HttpCode.FAIL
    data: Any = field(default_factory=dict)
    message: str

    def __init__(self, data: Any = None, message: str = None):
        super().__init__()
        self.data = data
        self.message = message


class FailException(CustomException):
    """通用失败异常"""
    pass


class NotFoundException(CustomException):
    """未找到数据异常"""
    code = HttpCode.NOT_FOUND


class UnauthorizedException(CustomException):
    """未授权异常"""
    code = HttpCode.UNAUTHORIZED


class ForbiddenException(CustomException):
    """无权限异常"""
    code = HttpCode.FORBIDDEN


class ValidationException(CustomException):
    """数据验证异常"""
    code = HttpCode.VALIDATION_ERROR
