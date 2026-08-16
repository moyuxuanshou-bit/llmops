from dataclasses import dataclass, field
from typing import Any
from flask import jsonify
from pkg.response.http_code import HttpCode


@dataclass
class Response:
    code: HttpCode = HttpCode.SUCCESS
    data: Any = field(default_factory=dict)
    message:str = ''

def to_json(response:Response = None):
    return jsonify(response)

def success_message(message: str):
    return to_json(Response(
        code=HttpCode.SUCCESS,
        data={},
        message=message
    ))

def success_data(data: Any):
    return to_json(Response(
        code=HttpCode.SUCCESS,
        data=data,
        message=''
    ))

def validation_error_message(message: Any):
    return to_json(Response(
        code=HttpCode.VALIDATION_ERROR,
        data=None,
        message=message,
    ))

def validation_error_data(data: Any):
    return to_json(Response(
        code=HttpCode.VALIDATION_ERROR,
        data=data,
        message='',
    ))