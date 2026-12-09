# pytest_jenkins_learn

FinTrade Simulator（FastAPI + MySQL + Redis）的接口自动化测试框架。

被测服务与 pytest **不在同一个项目或环境**，所有接口统一通过 HTTP 调用，基于 `requests` + 自动生成的 API 类，**不使用 `fastapi.testclient.TestClient`**。

## 当前能力

- **API 自动生成**：从 Swagger/OpenAPI 规范按 tag 生成 Python API 类，字段变化只重新生成，不改用例签名。
- **统一请求层**：`BaseAPI` 负责路径参数、query/body 组装、Allure 请求/响应留痕，统一返回 `ApiResponse`。
- **会话管理**：`ApiSession` 继承 `requests.Session`，支持自动登录、token 保存、Authorization 注入、自动登出。
- **多用户切换**：`SessionManager` 管理多个已登录用户，`sessions.use(alias)` 切换 active 用户，已创建的 API 实例自动跟随。
- **每例隔离**：conftest 自动为每个用例动态注册用户并登录，结束后登出并清理。
- **外部服务调用**：默认访问 `http://localhost:30080`（经 nginx 转发），地址统一在 `api/session.py` 的 `DEFAULT_BASE_URL` 配置。

## 目录结构

```text
pytest_jenkins_learn/
├── conftest.py                    # 全局 fixture：会话、每例用户、匿名客户端、额外用户工厂
├── requirements.txt               # pytest / allure-pytest / PyYAML / requests
├── api/
│   ├── base.py                    # BaseAPI + ApiResponse：请求模板与 Allure 留痕
│   ├── session.py                 # ApiSession + SessionManager：requests 会话、自动登录、多用户管理
│   ├── __init__.py                # API 层对外导出
│   └── generated/                 # OpenAPI 自动生成的接口类
│       ├── auth_api.py
│       ├── user_api.py
│       ├── wallet_api.py
│       ├── trade_api.py
│       ├── ops_api.py
│       ├── probe_api.py
│       ├── __init__.py
│       └── _manifest.json         # 生成规范指纹，用于 --check 漂移检查
├── tools/
│   └── gen_api_from_swagger.py    # Swagger/OpenAPI → Python API 类生成器
├── keywords/
│   ├── auth_kw.py                 # 认证关键字示例（旧写法兼容）
│   └── wallet_kw.py               # 钱包关键字示例
├── testcases/
│   └── tradeapp/                  # FinTrade 场景用例
│       ├── test_users.py
│       ├── test_wallet.py
│       └── test_trading.py
├── pytest.ini / pyproject.toml    # pytest 与工程配置
└── Jenkinsfile / Dockerfile       # CI 与容器配置（待进一步集成）
```

## 安装依赖

```bash
cd /home/lawwaikit/workspace/pytest_jenkins_learn
python -m pip install -r requirements.txt
```

启动 FinTrade 服务并确保 nginx 转发到：

```text
http://localhost:30080
```

如需改地址，修改 `api/session.py`：

```python
DEFAULT_BASE_URL = "http://localhost:30080"
```

## 运行测试

```bash
# 全部用例
python -m pytest -q

# 只跑 tradeapp 用例
python -m pytest -q testcases/tradeapp

# 收集用例，不执行
python -m pytest --collect-only -q

# 生成 Allure 结果
python -m pytest -q --alluredir=allure-results
allure serve allure-results
```

## 重新生成 API 代码

从本地 FastAPI 源码生成（无需启动服务）：

```bash
python tools/gen_api_from_swagger.py \
  --app main:app \
  --app-path ../docker_learn/fastapi/app \
  --out api/generated
```

从运行中的服务生成：

```bash
python tools/gen_api_from_swagger.py \
  --url http://localhost:30080/openapi.json \
  --out api/generated
```

CI 漂移检查：

```bash
python tools/gen_api_from_swagger.py \
  --app main:app \
  --app-path ../docker_learn/fastapi/app \
  --check
```

生成类由脚本维护，**不要手动编辑 `api/generated/*.py`**。

## 用例写法

正常场景直接用生成的 API 类，active 用户的 token 由 `ApiSession` 自动注入：

```python
from api.generated.wallet_api import WalletAPI

def test_deposit(active_user):
    response = WalletAPI().deposit(body={"amount_cents": 12500})
    assert response.status_code == 200, response.text
```

注册、登录失败、匿名访问等场景使用 `anonymous_client`：

```python
from api.generated.auth_api import AuthAPI

def test_login_wrong_password(active_user, anonymous_client):
    response = AuthAPI(client=anonymous_client).login(
        body={"username": active_user.user.username, "password": "Wrong@123456"}
    )
    assert response.status_code == 401
```

多用户场景：

```python
def test_two_users(make_user):
    buyer = make_user("buyer")
    seller = make_user("seller")

    WalletAPI(client=buyer).get_balance()
    WalletAPI(client=seller).get_balance()
```

临时切换用户：

```python
def test_temp_switch(make_user, sessions):
    make_user("bob")
    with sessions.using("bob"):
        WalletAPI().get_balance()
```

## 设计约定

- API 层不写死状态码断言，业务期望由关键字层或用例判断。
- 生成类方法签名固定为 `path_params / query / body / headers`，接口字段变化不破坏用例。
- 关键字层负责组装业务参数；生成类只负责把参数转成 HTTP 请求。
- 交易用例价格从行情接口动态获取，不在用例里硬编码。
- 每个用例结束自动登出并清空会话注册表，避免用户间污染。

## 后续计划

1. 案例数据 YAML 化，金额、数量、异常码参数化；
2. 引入 `env.yaml` + `--env`，替掉 `DEFAULT_BASE_URL` 硬编码；
3. 数据清理增强：DB 兜底清理、`--keep-data` 调试开关；
4. Jenkins 参数透传 `TEST_ENV` / `TEST_SCOPE`，保留 Allure history；
5. Allure 增加 categories、失败附件和 epic/feature/story 分层。


# 更新日志
2026年11月30日18:56:16 研究webhook2
2026年12月2日01:25:09 研究worker kv 转发 
2026年12月2日18:22:58 研究multibranch
2026年12月7日17:20:38 测试webhook
2026年12月8日17:59:58 研究PR是否触发
2026年12月9日15:06:42 研究PR是否触发
2026年12月9日15:46:49 Jenkins上配置了Filter by name (with wildcards)，过滤 multi/*，导致PR扫描不到了
2026年12月9日16:12:23 研究质量门禁
2026年12月9日16:24:49 研究质量门禁2
2026年12月9日16:28:19 删除失败的测试