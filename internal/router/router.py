from dataclasses import dataclass
from injector import inject
from flask import Flask,Blueprint
from internal.handler import AppHandler


@inject
@dataclass
class Router:
    app_handler:AppHandler
    def register_route(self,app:Flask):
        bp = Blueprint('llmops',__name__,url_prefix='')
        bp.add_url_rule(
            rule='/ping',
            methods=['GET'],
            view_func=self.app_handler.ping,
        )

        bp.add_url_rule(
            rule='/app/completion',
            methods=['POST'],
            view_func=self.app_handler.completion,
        )

        app.register_blueprint(bp)