from internal.extension import db
from internal.model import App


class AppService:
    def create_app(self,name:str,description:str=''):
        app = App(name=name,description=description)
        db.session.add(app)
        db.session.commit()
        return app

    def get_app(self,app_id) -> App:
        return db.session.get(App,app_id)

    def update_app(self,app_id,**kwargs) -> App:
        app = self.get_app(app_id)
        if not app:
            return None
        for key,value in kwargs.items():
            setattr(app,key,value)
        db.session.commit()
        return app

    def delete_app(self,app_id) -> bool:
        app=self.get_app(app_id)
        if not app:
            return False
        db.session.delete(app)
        db.session.commit()
        return True