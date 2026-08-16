import dotenv
from flask_sqlalchemy import SQLAlchemy
from injector import Injector
from config import Config

from internal import Http
from internal.router import Router

dotenv.load_dotenv()

injector=Injector()
app=Http(
    __name__,
    router=injector.get(Router),
    config=Config(),
    db=injector.get(SQLAlchemy)
)

if __name__ == '__main__':
    print(app.url_map)
    app.run()