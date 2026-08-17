from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from injector import Module, Binder, Injector

from internal.extension import db, migrate


class ExtensionModule(Module):
    def configure(self,binder: Binder) -> None:
        binder.bind(SQLAlchemy,to=db)
        binder.bind(Migrate, to=migrate)

injector = Injector(modules=[ExtensionModule])