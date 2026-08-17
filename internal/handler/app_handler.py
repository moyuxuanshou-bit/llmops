from dataclasses import dataclass
from injector import inject
from openai import OpenAI
import os
from flask import request

from internal.exception import ValidationException
from internal.server import AppService
from pkg.response import validation_error_data, success_data
from internal.schema import CompletionReq


@inject
@dataclass
class AppHandler:
    def ping(self):
        raise ValidationException(data={"query": ["必填"]}, message="参数错误")
        # return {'ping': 'pong'}

    def completion(self):
        req = CompletionReq()
        if not req.validate():
            raise ValidationException(data=req.errors, message="参数错误")
        query = req.query.data

        client = OpenAI(
            api_key=os.getenv('OPENAI_API_KEY'),
            base_url=os.getenv('OPENAI_BASE_URL')
        )

        completion = client.chat.completions.create(
            model='gpt-5.4-mini',
            messages=[
                {'role': 'system', 'content': '你是一个AI助手,负责根据用户提供的提示生成回答'},
                {'role': 'user', 'content': query}
            ]
        )

        content = completion.choices[0].message.content

        return success_data(data=content)

    app_service: AppService

    def create_app(self):
        app = self.app_service.create_app(name='测试应用', description='阶段二测试')
        return success_data({'id': str(app.id), 'name': app.name})