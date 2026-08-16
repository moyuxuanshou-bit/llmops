# 🚀 LLMOps 项目学习教程 · 阶段二
> 基于 `LLMops_project(5)/z_readme/README_2.md` 提炼优化
> 学习方式：**注释 + 代码**，每步先讲"为什么"，再动手写代码

---

## 📋 阶段二目标

在阶段一骨架（Http + Router + AppHandler）上，把项目从"玩具"升级成"工程"：

```
阶段一：只有一个 ping 接口的骨架
阶段二：真实业务接口（AI 聊天）+ 参数校验 + 统一响应 + 异常处理 + 测试 + 数据库
```

| 知识点 | 说明 |
|---|---|
| OpenAI 接口 | 调用大模型，做真正的 AI 聊天接口 |
| .env 环境变量 | 密钥/配置不写死在代码里 |
| FlaskForm 校验 | 接口参数验证（wtforms） |
| Config 配置类 | Flask 配置统一管理 |
| 统一响应包装 | 所有接口输出固定 JSON 格式 |
| 自定义异常 | 业务错误统一处理，不暴露给用户 |
| pytest 测试 | 程序员自己写的自动化测试 |
| SQLAlchemy + Postgres | 数据库连接、ORM 模型、增删改查 |
| flask-migrate | 数据表版本管理（迁移） |

---

## 🔧 Step 0：安装新依赖

```bash
# 在虚拟环境激活状态下执行
pip install --upgrade openai          # OpenAI 客户端
pip install python-dotenv             # .env 配置加载
pip install Flask-WTF                 # 表单参数校验
pip install pytest==8.4.2             # 单元测试
pip install flask-sqlalchemy          # ORM 数据库
pip install flask-migrate             # 数据迁移
pip install psycopg2-binary           # Postgres 驱动（binary 免编译，比 psycopg2 好装）
```

> 💡 README 写的是 `psycopg2`（需编译），Windows 上推荐 `psycopg2-binary`（免编译直接装）。

---

## ✍️ Step 1：OpenAI 配置 + .env 环境变量

### 1.1 为什么用 .env？

密钥（API Key）是敏感信息，**不能写死在代码里**（代码可能上传 GitHub 泄露）。.env 文件单独存放，且加入 `.gitignore` 不提交。

### 1.2 创建 .env 文件（项目根目录）

```
# Flask基础配置
DEBUG=True
FLASK_ENV=development

# WTF_CSRF 开关
WTF_CSRF_ENABLED=False

# OpenAI配置（用你的真实 Key）
OPENAI_API_KEY=sk-xxxxx
OPENAI_BASE_URL=https://api.ephone.chat/v1

# 数据库连接配置（阶段 7 用到）
SQLALCHEMY_DATABASE_URI=postgresql://postgres:你的密码@127.0.0.1:5432/llmops?client_encoding=utf8
SQLALCHEMY_POOL_SIZE=30
SQLALCHEMY_POOL_RECYCLE=3600
SQLALCHEMY_ECHO=true
```

### 1.3 安装并加载 dotenv

```bash
pip install python-dotenv
```

在 `app/http/app.py` 顶部加一行（启动时加载 .env 全部配置）：

```python
# app/http/app.py
import dotenv

dotenv.load_dotenv()   # ← 项目启动即加载 .env，之后 os.getenv() 能读到所有配置
```

> 💡 后续 Config 类会把这一行"收编"进去，启动时自动加载。

---

## ✍️ Step 2：创建 OpenAI 聊天接口 completion

### 2.1 视图方法：`internal/handler/app_handler.py`

```python
# internal/handler/app_handler.py
import os
from openai import OpenAI

# 在 AppHandler 类中新增视图方法：
def completion(self):
    '''聊天接口：接收用户提问，调用 OpenAI 返回回答'''
    # ① 从 POST 请求的 JSON 中提取 query 参数
    query = request.json.get("query")

    # ② 构建 OpenAI 客户端（配置从 .env 读取）
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )

    # ③ 发起聊天请求
    completion = client.chat.completions.create(
        model="gpt-3.5-turbo-16k",
        messages=[
            {"role": "system", "content": "你是一个AI助手，负责根据用户提供的提示生成回答"},
            {"role": "user", "content": query}
        ]
    )

    # ④ 提取回答内容
    content = completion.choices[0].message.content

    # ⑤ 返回给前端
    return content
```

### 2.2 注册路由：`internal/router/router.py`

在 `register_route` 的蓝图中加一条路由：

```python
# internal/router/router.py（register_route 方法内）
bp.add_url_rule(
    rule="/app/completion",       # POST 接口路径
    methods=["POST"],
    view_func=self.app_handler.completion,
)
```

### 2.3 用 Postman/Apifox 测试

```
方法: POST
URL:  http://127.0.0.1:5000/app/completion
Body: raw → JSON
```

```json
{
  "query": "你好，你是谁？"
}
```

> 💡 补充：`dotenv.load_dotenv()` 加载后，`client = OpenAI()` 也可以不传参数——OpenAI 库自动从环境变量读 `OPENAI_API_KEY`。

### 2.4 在 completion 中增加异常捕获

#### 为什么需要 try/except？

`client.chat.completions.create(...)` 是一次网络请求，可能因为以下原因失败：

- API Key 无效
- base_url 配置错误
- 网络超时
- 模型服务异常
- 返回数据格式不正确

如果不捕获异常，请求失败时接口会直接崩掉，前端拿不到友好的错误提示。

#### 做法

在 `completion()` 中把模型调用部分放进 `try/except`，如果调用失败，就返回统一的错误响应。

```python
def completion(self):
    req = CompletionReq()
    if not req.validate():
        return validation_error_data(req.errors)

    query = req.query.data

    try:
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
        return success_data({"content": content})

    except Exception as e:
        return validation_error_data({"error": [str(e)]})
```

#### 说明

- 参数校验失败：直接返回 `validation_error_data(req.errors)`
- 模型调用成功：返回 `success_data({"content": content})`
- 模型调用失败：进入 `except`，返回错误信息给前端

---

## ✍️ Step 3：接口参数校验（FlaskForm / wtforms）

### 3.1 为什么校验？

用户可能传空、传超长文本、传非法类型。**接口必须自己校验输入**，而不是让下游（AI/数据库）崩掉。

### 3.2 创建校验类：`internal/schema/app_schema.py`

```python
# internal/schema/app_schema.py
# 作用：定义所有接口的请求参数校验规则
from flask_wtf import FlaskForm
from wtforms.fields.simple import StringField
from wtforms.validators import DataRequired, Length


class CompletionReq(FlaskForm):
    """基础聊天请求验证"""
    # 声明 query 字段：请求中必须带这个参数
    query = StringField(
        label='query',                          # 参数名（与前端约定一致）
        validators=[
            DataRequired(message='用户提问是必填的'),      # 必填
            Length(min=1, max=2000, message='用户的提问最大程度为2000字'),  # 长度限制
        ]
    )
```

### 3.3 暴露校验类：`internal/schema/__init__.py`

```python
# internal/schema/__init__.py
from .app_schema import CompletionReq

__all__ = [
    'CompletionReq'
]
```

### 3.4 解决 CSRF 问题（重要坑）

WTF 表单默认启用 CSRF 防护，但**纯 API 接口不需要**（没有 cookie 会话）。在 Config 类中关闭它（Step 4 一起做）。

---

## ✍️ Step 4：Config 配置类（Flask 配置统一管理）

### 4.1 为什么需要 Config？

Flask 的配置（DEBUG、CSRF、数据库地址…）需要一个统一来源。项目用 **Config 类** 从 .env 读取，再注入 Flask。

### 4.2 默认配置：`config/default_config.py`

```python
# config/default_config.py
# 作用：所有配置项的默认值（.env 没写时的兜底）

DEFAULT_CONFIG = {
    # flask 基本配置（key 与 Flask 配置项名称一致）
    "DEBUG": "True",
    "WTF_CSRF_ENABLED": "False",

    # SQLAlchemy 默认配置值
    "SQLALCHEMY_DATABASE_URI": "",
    "SQLALCHEMY_POOL_SIZE": 30,
    "SQLALCHEMY_POOL_RECYCLE": 3600,
    # 从env加载配置信息的默认值，所以这里要写成字符串
    "SQLALCHEMY_ECHO": "True",
}
```

### 4.3 配置读取类：`config/config.py`

```python
# config/config.py
# 作用：Config 类 —— 读取 .env 中的配置，注入给 Flask 对象
import os
from .default_config import DEFAULT_CONFIG


# 读取env配置信息的基本方法（缺省时用默认值）
def _get_env(key: str):
    return os.getenv(key, DEFAULT_CONFIG.get(key))


# 读取boolean配置数据的方法（.env 里存的是字符串 "True"/"False"）
def _get_bool_env(key: str):
    value = _get_env(key)
    return value.lower() == 'true' if value is not None else False


class Config:
    '''读取.env文件中关于Flask的相关配置信息，将该类对象注入给Flask对象'''

    def __init__(self):
        self.DEBUG = _get_bool_env("DEBUG")
        # 暂时关闭 WTF的CSRF保护（API接口不需要）
        self.WTF_CSRF_ENABLED = _get_bool_env("WTF_CSRF_ENABLED")

        # Flask_sqlalchemy配置加载（阶段7用）
        self.SQLALCHEMY_DATABASE_URI = _get_env("SQLALCHEMY_DATABASE_URI")
        self.SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_size": int(_get_env("SQLALCHEMY_POOL_SIZE")),
            "pool_recycle": int(_get_env("SQLALCHEMY_POOL_RECYCLE")),
        }
        self.SQLALCHEMY_ECHO = _get_bool_env("SQLALCHEMY_ECHO")
```

> 💡 **为什么 env 的值要转类型**：os.getenv 读到的永远是字符串，而 Flask 需要 bool/int，所以写 `_get_bool_env` / `int()` 转换。

### 4.4 暴露 Config：`config/__init__.py`

```python
# config/__init__.py
from .config import Config

__all__ = [
    'Config'
]
```

### 4.5 修改 Http 类加载配置：`internal/server/http.py`

```python
# internal/server/http.py
from flask import Flask
from config import Config
from internal.router import Router


class Http(Flask):
    '''Http服务引擎'''

    def __init__(
            self,
            *args,
            config: Config,    # 参数2：Flask配置信息读取对象
            router: Router,    # 参数1：路由配置工具类对象
            **kwargs):

        # ① 调用父类构造函数初始化
        super().__init__(*args, **kwargs)

        # ② 关联路由配置
        router.register_route(self)

        # ③ 初始化应用配置（Flask 的 config 属性加载 Config 对象）
        self.config.from_object(config)
```

### 4.6 修改启动文件：`app/http/app.py`

```python
# app/http/app.py
from injector import Injector
from config import Config
from internal.router import Router
from internal.server import Http

injector = Injector()

app = Http(
    __name__,
    router=injector.get(Router),   # 参数1
    config=Config(),               # 参数2
)

if __name__ == '__main__':
    print(app.url_map)
    app.run()
```

### 4.7 改造 completion 方法使用校验

```python
# internal/handler/app_handler.py 中
def completion(self):
    """聊天接口（带参数校验）"""
    # ① 创建校验对象，验证请求参数
    req = CompletionReq()
    if not req.validate():
        # 验证失败：返回错误信息（阶段5的响应函数）
        return validation_error_data(req.errors)

    # ② 校验通过，从校验对象中获取参数
    query = req.query.data

    # ③ 构建 OpenAI 客户端并请求
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )
    completion = client.chat.completions.create(
        model="gpt-3.5-turbo-16k",
        messages=[
            {"role": "system", "content": "你是一个AI助手"},
            {"role": "user", "content": query}
        ]
    )
    content = completion.choices[0].message.content

    # ④ 返回响应（阶段5的响应函数）
    return success_data({"content": content})
```

> 💡 验证：用 Postman 不传 query 或传超长文本，会看到错误信息而不是崩溃。

---

## ✍️ Step 5：统一响应接口（规范 JSON 输出）

### 5.1 为什么统一响应？

HTTP 状态码只有 200/404/500 等有限几种，但**业务状态**多种多样（验证失败、未授权、无权限…）。所以：
- HTTP 状态码保持 200
- **业务状态码**放在 JSON body 里，前端根据 `code` 判断业务结果

### 5.2 业务状态码枚举：`pkg/response/http_code.py`

```python
# pkg/response/http_code.py
from enum import Enum


# 每个枚举值既是枚举成员，也是字符串（str, Enum 双继承）
class HttpCode(str, Enum):
    """http基础业务状态码"""
    SUCCESS = "success",            # 成功状态
    FAIL = "fail",                  # 失败状态
    NOT_FOUND = "not_found",        # 未找到
    UNAUTHORIZED = "unauthorized",  # 未授权
    FORBIDDEN = "forbidden",        # 无权限
    VALIDATION_ERROR = "validation_error",  # 数据验证错误
```

### 5.3 响应格式类 + 响应函数：`pkg/response/response.py`

```python
# pkg/response/response.py
# 作用：统一接口响应格式 + 各种场景的响应包装函数
from dataclasses import dataclass, field
from typing import Any

from flask import jsonify

from pkg.response import HttpCode


# 项目中统一的响应格式类（字典）
@dataclass
class Response:
    """基础HTTP接口响应格式"""
    # 响应状态码 默认success
    code: HttpCode = HttpCode.SUCCESS
    # 业务响应数据 默认为{} 使用field的默认工厂函数产生空字典
    data: Any = field(default_factory=dict)
    # 响应文本消息
    message: str = ""


# 将自定义Response对象转换为Flask的JSON响应
def to_json(response: Response = None):
    return jsonify(response)


# 成功响应：只有message（无数据）
def success_message(message: str):
    return to_json(Response(
        code=HttpCode.SUCCESS,
        data={},
        message=message
    ))


# 成功响应：只有data（无message）
def success_data(data: Any):
    return to_json(Response(
        code=HttpCode.SUCCESS,
        data=data,
        message=""
    ))


# 验证失败响应：只有message
def validation_error_message(message: str):
    return to_json(Response(
        code=HttpCode.VALIDATION_ERROR,
        data=None,
        message=message,
    ))


# 验证失败响应：只有data
def validation_error_data(data: Any):
    return to_json(Response(
        code=HttpCode.VALIDATION_ERROR,
        data=data,
        message="",
    ))
```

### 5.4 暴露所有内容：`pkg/response/__init__.py`

```python
# pkg/response/__init__.py
from .http_code import HttpCode
from .response import (
    Response,
    to_json,
    success_message,
    success_data,
    validation_error_message,
    validation_error_data,
)

__all__ = [
    'HttpCode', 'Response', 'to_json',
    'success_message', 'success_data',
    'validation_error_message', 'validation_error_data',
]
```

### 5.5 响应格式示例（前端看到的统一结构）

```json
{
  "code": "success",
  "data": {"content": "我是AI助手..."},
  "message": ""
}
```

---

## ✍️ Step 6：异常统一处理（错误不暴露给用户）

### 6.1 为什么？

Flask 默认把异常渲染成 **HTML 错误页**，会暴露堆栈信息给用户（不安全、不友好）。需要改为 **JSON 统一格式**。

### 6.2 自定义异常基类 + 子类：`internal/exception/exception.py`

```python
# internal/exception/exception.py
# 作用：根据 HttpCode 中定义的错误情况，分别定义自定义异常
# 抛出异常 → Http类统一捕获 → 转为 JSON 响应
from dataclasses import field
from typing import Any

from pkg.response import HttpCode


# 自定义异常基类（类似于自定义的Response）
class CustomException(Exception):
    """基础自定义异常信息类"""
    code: HttpCode = HttpCode.FAIL
    data: Any = field(default_factory=dict)
    message: str

    def __init__(self, data: Any = None, message: str = None):
        super().__init__()
        self.data = data
        self.message = message


# 各种具体的业务异常类（继承基类，各自指定状态码）
class FailException(CustomException):
    """通用失败异常"""
    pass


class NotFoundException(CustomException):
    """未找到数据异常"""
    code = HttpCode.NOT_FOUND


class UnauthorizedException(CustomException):
    """未授权异常"""
    code = HttpCode.UNAUTHORIZED


class ForbiddenException(CustomException):
    """无权限异常"""
    code = HttpCode.FORBIDDEN


class ValidationException(CustomException):
    """数据验证异常"""
    code = HttpCode.VALIDATION_ERROR
```

### 6.3 暴露异常：`internal/exception/__init__.py`

```python
# internal/exception/__init__.py
from .exception import (
    CustomException,
    FailException,
    NotFoundException,
    UnauthorizedException,
    ForbiddenException,
    ValidationException,
)

__all__ = [
    'CustomException', 'FailException', 'NotFoundException',
    'UnauthorizedException', 'ForbiddenException', 'ValidationException',
]
```

### 6.4 测试抛异常（体验一下默认行为）

```python
# internal/handler/app_handler.py 的 ping 方法中临时加：
def ping(self):
    # 测试：抛出自定义异常
    raise ValidationException(data={"query": ["必填"]}, message="参数错误")
    # 访问 /ping 观察：先看到HTML错误页（默认），再观察 JSON（配置后）
```

### 6.5 修改 Http 类：注册异常处理器 + 写处理函数

```python
# internal/server/http.py
from flask import Flask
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
            router: Router,
            **kwargs):

        super().__init__(*args, **kwargs)
        router.register_route(self)
        self.config.from_object(config)

        # ④ 注册异常处理器：项目中所有异常，统一由一个函数处理
        self.register_error_handler(Exception, self._register_error_handle)

    # 自定义异常处理函数：把异常输出转换为统一响应接口
    def _register_error_handle(self, error: Exception):
        # ① 如果是我们定义的自定义异常：提取 code/message/data
        if isinstance(error, CustomException):
            return to_json(Response(
                code=error.code,
                data=error.data if error.data else {},
                message=error.message,
            ))

        # ② 不是自定义异常（系统异常）
        if self.debug or os.environ.get('FLASK_ENV') == 'development':
            # 开发/调试模式下直接抛出（方便看堆栈）
            raise error
        else:
            # 生产模式下包装为 JSON 返回，不暴露堆栈
            return to_json(Response(
                code=HttpCode.FAIL,
                data={},
                message=str(error),
            ))
```

> 💡 注意：`import os` 也要加到 http.py。

---

## ✍️ Step 7：pytest 单元测试（程序员自己的测试）

### 7.1 测试文件结构规则

```
test/ 目录下，路径与被测包对应，文件以 test_ 开头或 _test 结尾
例如：internal/handler/app_handler.py → test/handler_test/test_app_handler.py
```

### 7.2 简单测试示例：`test/handler_test/test_app_handler.py`

```python
# test/handler_test/test_app_handler.py
# 注意：类名以 Test 开头，测试方法以 test_ 开头


class TestAppHandler:
    """AppHandler 视图函数测试"""

    def test_example(self):
        """简单测试"""
        print('test_example')
        assert 1 == 1   # 断言：条件为真则通过
```

### 7.3 pytest 常用命令

```bash
# 运行文件夹内符合规则的所有用例
pytest folder_name

# 执行某个 Python 文件中的用例
pytest test_file.py

# 执行某个函数
pytest test_file.py::test_func

# 执行某个测试类的某个方法
pytest test_file.py::TestClass::test_method

# -s: 显示 print 输出；-v: 显示详细信息
pytest -s
pytest -v
```

> ⚠️ 注意：要进入测试文件所在目录执行！

### 7.4 conftest.py：配置测试环境（fixture）

```python
# test/conftest.py
# 作用：pytest 自动加载此文件，提供测试夹具（fixture）
import pytest

# 导入app对象以供测试
from app.http.app import app


@pytest.fixture
def client():
    """测试客户端：模拟前端发请求"""
    # 开启测试模式
    app.config['TESTING'] = True
    # 获取测试client对象
    with app.test_client() as client:
        yield client
```

### 7.5 用 fixture 测试接口：`test/handler_test/test_app_handler.py`

```python
# test/handler_test/test_app_handler.py
import pytest
from pkg.response import HttpCode


class TestAppHandler:
    """AppHandler 视图函数测试"""

    def test_example(self):
        assert 1 == 1

    # client 参数会自动从 conftest.py 的 fixture 注入
    def test_completion(self, client):
        """测试聊天接口"""
        resp = client.post("/app/completion", json={"query": "你好请介绍LLM的发展历史?"})
        # 断言 HTTP 状态码
        assert resp.status_code == 200
        # 断言业务状态码
        assert resp.json.get("code") == HttpCode.SUCCESS
        print("response:", resp.json)

    # 批量传多组参数，简化测试用例
    @pytest.mark.parametrize("params", (
        {"query": "你好你是谁?", "name": "jack"},
        {"query": None, "name": None},
    ))
    def test_completion2(self, params, client):
        """参数化测试：多组用例"""
        resp = client.post('/app/completion', json={"query": params['query']})
        assert resp.status_code == 200

        # 不同参数不同断言
        if params['query'] is None or len(params['query']) > 2000:
            assert resp.json.get("code") == HttpCode.VALIDATION_ERROR
        else:
            assert resp.json.get("code") == HttpCode.SUCCESS
        print("response:", resp.json)
```

### 7.6 pytest.ini（项目根目录）

```ini
[pytest]
# 修改 .pytest_cache 目录生成位置（在源码文件夹内查看）
cache_dir = .pytest_cache
```

---

## ✍️ Step 8：数据库连接（flask_sqlalchemy + Postgres）

> ⚠️ 前置条件：PostgreSQL 已安装并启动（README_1 Step 9），密码设为 postgres。

### 8.1 创建数据库（pgAdmin4 或 psql 执行）

```sql
-- 创建项目数据库
CREATE DATABASE llmops;
-- 安装 uuid 扩展（表主键用）
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

### 8.2 .env 增加数据库配置

```
SQLALCHEMY_DATABASE_URI=postgresql://postgres:postgres@127.0.0.1:5432/llmops?client_encoding=utf8
SQLALCHEMY_POOL_SIZE=30
SQLALCHEMY_POOL_RECYCLE=3600
SQLALCHEMY_ECHO=true
```

> 💡 密码填你安装 Postgres 时设置的密码（我们建议 postgres）。

### 8.3 数据库扩展对象：`internal/extension/database_extension.py`

```python
# internal/extension/database_extension.py
# 作用：创建全局数据库连接对象（先不连接，等 Flask 初始化时绑定）
from flask_sqlalchemy import SQLAlchemy

# 创建数据库连接对象（尚未与任何 Flask 应用绑定）
db = SQLAlchemy()
```

### 8.4 暴露扩展：`internal/extension/__init__.py`

```python
# internal/extension/__init__.py
from .database_extension import db

__all__ = [
    'db'
]
```

### 8.5 修改 Http 类：增加 db 参数并绑定

```python
# internal/server/http.py
from flask_sqlalchemy import SQLAlchemy
from internal.extension import db  # 全局 db 对象

def __init__(
        self,
        *args,
        config: Config,       # 参数2
        db: SQLAlchemy,       # 参数3：数据库连接对象
        router: Router,       # 参数1
        **kwargs):
    ...
    # ⑤ 将db对象与flask对象关联（db才能从flask读取数据库配置）
    db.init_app(self)
```

### 8.6 修改启动文件 + module.py（依赖注入绑定）

**创建 `app/http/module.py`**（用 injector 绑定已创建的对象）：

```python
# app/http/module.py
from flask_sqlalchemy import SQLAlchemy
from injector import Module, Binder, Injector

from internal.extension import db


class ExtensionModule(Module):
    """injector模块：将已定义好的对象与其类进行绑定"""

    def configure(self, binder: Binder) -> None:
        # 绑定SQLAlchemy类与db对象
        # 之后 injector.get(SQLAlchemy) 返回的就是 db 对象
        binder.bind(SQLAlchemy, to=db)


# 将Module类和injector绑定（组合根）
injector = Injector(modules=[ExtensionModule])
```

**修改 `app/http/app.py`**：

```python
# app/http/app.py
import dotenv
from flask_sqlalchemy import SQLAlchemy
from config import Config
from internal.router import Router
from internal.server import Http
from .module import injector  # 从 module.py 导入 injector（而非新建）

# 工程启动时即加载env配置
dotenv.load_dotenv()

# 创建Flask应用
app = Http(
    __name__,
    router=injector.get(Router),          # 参数1 Router路由工具对象
    config=Config(),                      # 参数2 配置
    db=injector.get(SQLAlchemy),          # 参数3 数据库连接对象（返回 db）
)

if __name__ == '__main__':
    print(app.url_map)
    app.run()
```

> 💡 这一步体现了依赖注入的威力：`injector.get(SQLAlchemy)` 自动返回已绑定的 db 对象，app.py 不关心 db 怎么来的。

---

## ✍️ Step 9：ORM 模型 + 增删改查

### 9.1 创建模型：`internal/model/app.py`

```python
# internal/model/app.py
# 作用：App 模型 —— 对应数据库 app 表
from sqlalchemy import Column, String, Text, DateTime, UUID
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from internal.extension import db


class App(db.Model):
    """AI应用基础模型类"""
    __tablename__ = "app"

    id = Column(PG_UUID, primary_key=True, server_default=text("uuid_generate_v4()"))
    name = Column(String(255), nullable=False, server_default=text("''::character varying"))
    description = Column(Text, nullable=False, server_default=text("''::text"))
    status = Column(String(255), nullable=False, server_default=text("''::character varying"))
    created_at = Column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP(0)"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(0)"),
        server_onupdate=text("CURRENT_TIMESTAMP(0)"),
    )
```

> 💡 **程序默认值 vs 服务器默认值**：`server_default` 是数据库层的默认值（建表时生效）；`default` 是代码层的（创建对象时生效）。开发阶段建议两者都设置，且不强制非空，方便迁移。

### 9.2 暴露模型：`internal/model/__init__.py`

```python
# internal/model/__init__.py
from .app import App

__all__ = [
    'App'
]
```

### 9.3 业务服务层：`internal/service/appservice.py`

```python
# internal/service/appservice.py
# 作用：AppService 业务类 —— 封装数据库增删改查
from internal.extension import db
from internal.model import App


class AppService:
    """App 业务服务：数据库CRUD操作"""

    def create_app(self, name: str, description: str = "") -> App:
        """创建App"""
        app = App(name=name, description=description)
        db.session.add(app)      # 加入会话
        db.session.commit()      # 提交事务
        return app

    def get_app(self, app_id) -> App:
        """根据ID查询单个App"""
        return db.session.get(App, app_id)

    def update_app(self, app_id, **kwargs) -> App:
        """根据ID修改App"""
        app = self.get_app(app_id)
        if not app:
            return None
        for key, value in kwargs.items():
            setattr(app, key, value)
        db.session.commit()
        return app

    def delete_app(self, app_id) -> bool:
        """根据ID删除App"""
        app = self.get_app(app_id)
        if not app:
            return False
        db.session.delete(app)
        db.session.commit()
        return True
```

### 9.4 暴露服务：`internal/service/__init__.py`

```python
# internal/service/__init__.py
from .appservice import AppService

__all__ = [
    'AppService'
]
```

### 9.5 在 AppHandler 中测试 CRUD（阶段 8 验证）

```python
# internal/handler/app_handler.py
from internal.service import AppService


@inject
@dataclass
class AppHandler:
    # 注入业务服务（阶段二后容器自动创建）
    app_service: AppService

    def create_app(self):
        """测试创建App"""
        app = self.app_service.create_app(name="测试应用", description="阶段二测试")
        return success_data({"id": str(app.id), "name": app.name})
```

---

## ✍️ Step 10：flask_migrate 数据迁移（表结构版本管理）

### 10.1 为什么需要迁移？

开发中表结构会不断变化（加字段、改类型）。**迁移 = 表结构的 git**：记录每次变更，可升级可回退。

### 10.2 创建迁移扩展：`internal/extension/migrate_extension.py`

```python
# internal/extension/migrate_extension.py
from flask_migrate import Migrate

# 创建数据迁移对象
migrate = Migrate()
```

### 10.3 更新 `internal/extension/__init__.py`

```python
# internal/extension/__init__.py
from .database_extension import db
from .migrate_extension import migrate

__all__ = [
    'db', 'migrate'
]
```

### 10.4 修改 Http 类：增加 migrate 参数

```python
# internal/server/http.py
from flask_migrate import Migrate
from internal.extension import db, migrate

def __init__(
        self,
        *args,
        config: Config,
        db: SQLAlchemy,
        migrate: Migrate,     # 参数4：数据迁移对象
        router: Router,
        **kwargs):
    ...
    # ⑤ 关联数据库
    db.init_app(self)
    # ⑥ 将migrate与flask、db绑定，指定迁移文件目录
    migrate.init_app(app=self, db=db, directory="internal/migration")
```

> 💡 模型类要在 Http 所在文件 import（让迁移工具能找到所有表）：`from internal.model import App`

### 10.5 修改 module.py 绑定 migrate

```python
# app/http/module.py
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from injector import Module, Binder, Injector

from internal.extension import db, migrate


class ExtensionModule(Module):
    def configure(self, binder: Binder) -> None:
        binder.bind(SQLAlchemy, to=db)
        binder.bind(Migrate, to=migrate)


injector = Injector(modules=[ExtensionModule])
```

### 10.6 修改 app.py 传入 migrate

```python
# app/http/app.py
from flask_migrate import Migrate

app = Http(
    __name__,
    router=injector.get(Router),      # 参数1
    config=Config(),                  # 参数2
    db=injector.get(SQLAlchemy),      # 参数3
    migrate=injector.get(Migrate),    # 参数4
)
```

### 10.7 迁移命令（终端执行）

```bash
# 查看当前项目的路由
flask --app app.http.app routes

# 初始化migrate环境（创建迁移目录，仅执行一次）
flask --app app.http.app db init

# 创建迁移文件（-m 是注释说明）
flask --app app.http.app db migrate -m 'db init'

# 执行迁移（生成数据表 + 迁移记录表）
flask --app app.http.app db upgrade

# 回退到上一版本
flask --app app.http.app db downgrade
# 回退到最初版本
flask --app app.http.app db downgrade base
```

> 💡 修改表设计后：重新 `db migrate -m '说明'` + `db upgrade`，即可更新表结构。

---

## 🎯 阶段二验收清单

- [ ] .env 创建，含 OPENAI 配置（+ 数据库配置）
- [ ] dotenv 加载生效，`os.getenv("OPENAI_API_KEY")` 能读到
- [ ] `/app/completion` 接口能用 Postman 调通，返回 AI 回答
- [ ] CompletionReq 校验：不传 query 返回 `validation_error`
- [ ] Config 类 + default_config.py 完成，Flask 加载配置
- [ ] HttpCode + Response + 响应函数完成，接口输出统一 JSON
- [ ] 自定义异常类完成，抛异常后返回 JSON 而非 HTML
- [ ] pytest 测试：conftest.py + TestAppHandler 跑通
- [ ] PostgreSQL 数据库创建，flask_sqlalchemy 连接成功
- [ ] App 模型 + AppService CRUD 跑通
- [ ] flask_migrate 迁移：db init / migrate / upgrade 成功建表

---

## 🔗 下一步（阶段三）

README_3：知识库模块（RAG）—— 文件上传、文档解析、向量化、检索，把 LangChain 真正集成进项目
