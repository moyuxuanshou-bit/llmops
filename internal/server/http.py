from flask import Flask
import os

from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from config import Config
from internal.exception import CustomException
from internal.router import Router
from pkg.response import HttpCode, Response, to_json


class Http(Flask):
    '''Http服务引擎'''

    def __init__(
            self,
            *args,
            config: Config,
            db: SQLAlchemy,
            migrate:Migrate,
            router: Router,
            **kwargs):

        super().__init__(*args, **kwargs)
        router.register_route(self)
        self.config.from_object(config)

        self.register_error_handler(Exception, self._register_error_handle)
        db.init_app(self)
        migrate.init_app(app=self,db=db,directory='internal/migration')

    def _register_error_handle(self, error: Exception):
        if isinstance(error, CustomException):
            return to_json(Response(
                code=error.code,
                data=error.data,
                message=error.message,
            ))

        if self.debug or os.environ.get('FLASK_ENV') == 'development':
            raise error
        else:
            return to_json(Response(
                code=HttpCode.FAIL,
                data={},
                message=str(error),
            ))
