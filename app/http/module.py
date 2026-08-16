from flask_sqlalchemy import SQLAlchemy
from injector import Module, Binder, Injector

from internal.extension import db


class ExtensionModule(Module):
    def configure(self,binder: Binder) -> None:
        binder.bind(SQLAlchemy,to=db)

injector = Injector(modules=[ExtensionModule])