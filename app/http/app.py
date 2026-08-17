import dotenv
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from injector import Injector
from config import Config

from app.http.module import injector
from internal import Http
from internal.router import Router

dotenv.load_dotenv()

app=Http(
    __name__,
    router=injector.get(Router),
    config=Config(),
    db=injector.get(SQLAlchemy),
    migrate=injector.get(Migrate),
)

if __name__ == '__main__':
    print(app.url_map)
    app.run()