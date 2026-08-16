DEFAULT_CONFIG = {
    # flask 基本配置（key 与 Flask 配置项名称一致）
    "DEBUG": "True",
    "WTF_CSRF_ENABLED": "False",

    # SQLAlchemy 默认配置值
    "SQLALCHEMY_DATABASE_URI": "postgresql://postgres:postgre@127.0.0.1:5432/llmops?client_encoding=utf8",
    "SQLALCHEMY_POOL_SIZE": 30,
    "SQLALCHEMY_POOL_RECYCLE": 3600,
    # 从env加载配置信息的默认值，所以这里要写成字符串
    "SQLALCHEMY_ECHO": "True",
}