from flask_wtf import FlaskForm
from wtforms.fields.simple import StringField
from wtforms.validators import DataRequired, Length


class CompletionReq(FlaskForm):
    query = StringField(
        label='query',
        validators=[
            DataRequired(message='用户提问是必填的'),
            Length(min=1, max=2000, message='用户的提问最大程度为2000字')
        ]
    )
