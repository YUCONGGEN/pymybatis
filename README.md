# PyMyBatis
## 当前版本不再维护，维护的版本被移入springbootAI： https://github.com/YUCONGGEN/springbootAI 框架里面，需要可以参考。

PyMyBatis 1.1.0 是一个 Python SQL Mapper 框架，提供 `#{...}` 参数绑定、注解 Mapper、XML 映射、动态 SQL、共享连接池、事务、分页和基础安全组件。它借鉴 Java MyBatis 的使用方式，但不是 Java MyBatis 的二进制或插件兼容实现。

当前状态为 Beta。SQLite 契约测试已覆盖核心会话、连接池和事务；MySQL、PostgreSQL、Oracle 必须在目标版本和驱动上执行集成测试后再用于生产。

## 当前能力

| 能力 | 状态 | 说明 |
|------|------|------|
| `SqlSession` CRUD | 可用 | `select`、`select_one`、`insert`、`update`、`delete`、`execute` |
| 注解 Mapper | 可用 | CRUD、`@ResultMap`、`@Options`、`@Param`、生成键回写和 Mapper 事务 |
| XML Mapper | 可用 | statement ID、结果映射、SQL 片段和动态标签 |
| 参数安全 | 可用 | `#{name}` 转换为驱动占位符；`${name}` 默认禁用 |
| 事务 | 可用 | 上下文管理、嵌套 rollback-only、异常回滚 |
| 连接池 | 可用 | 工厂级共享、按需扩容、超时、校验、泄漏告警、归还前回滚 |
| 分页 | 可用 | 页码分页和安全游标分页 |
| 本地查询缓存 | 可用 | 每个 Session 独立；写入后清空当前 Session 缓存 |
| 二级/Redis 缓存 | 基础组件 | 类可用，但不会仅凭配置自动接入 `SqlSession` |
| 拦截器 | 基础组件 | 可手工组成插件链，当前 Session 不会自动应用已注册拦截器 |
| 指标 | 基础组件 | Collector 可独立使用，当前 Session 不自动埋点 |
| 多数据源 | 配置级 | 一个工厂使用一个默认数据源；`@DataSource` 目前只保存元数据，运行时切换应创建多个工厂 |
| 批量 API | 未提供 | 当前没有 `session.batch_insert()` / `batch_update()` 高级方法 |

## 安装

```bash
cd mybatis
python -m pip install -e .
```

数据库和可选组件：

```bash
python -m pip install -e ".[mysql]"      # PyMySQL
python -m pip install -e ".[postgresql]" # psycopg2-binary
python -m pip install -e ".[oracle]"     # cx-Oracle
python -m pip install -e ".[redis]"      # Redis 二级缓存组件
python -m pip install -e ".[ast]"        # sqlglot AST 校验
python -m pip install -e ".[dev]"        # pytest 等开发工具
```

SQLite 使用 Python 标准库 `sqlite3`，无需安装额外驱动。

## 五分钟快速开始

下面的示例先用 SQLite 标准库执行建表，再把运行时 CRUD 交给 PyMyBatis。生产环境应使用正式迁移工具建表。

```python
import sqlite3

from pymybatis import build_session_factory


database_path = "./demo.db"
with sqlite3.connect(database_path) as connection:
    connection.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "name TEXT NOT NULL)"
    )

factory = build_session_factory({
    "datasource": {
        "driver": "sqlite",
        "database": database_path,
    },
    "pool": {
        "min_size": 1,
        "max_size": 5,
        "wait_timeout": 5,
        "leak_detection_enabled": True,
        "leak_timeout": 30,
    },
    "cache": {"enabled": True, "type": "lru", "ttl": 300},
    "security": {
        "block_ddl": True,
        "sql_injection_detection": True,
        "sensitive_data_masking": False,
        "allow_raw_params": False,
    },
})

try:
    with factory.open_session() as session:
        session.insert(
            "INSERT INTO users(name) VALUES (#{name})",
            {"name": "Alice"},
        )
        users = session.select(
            "SELECT id, name FROM users WHERE name = #{name}",
            {"name": "Alice"},
        )
        print(users)
finally:
    factory.close()
```

关键规则：

- `SqlSessionFactory` 拥有共享连接池，应用退出时必须 `close()`。
- `with factory.open_session()` 会自动归还连接，但不会关闭工厂。
- `#{name}` 是参数绑定；不要把客户端值拼进 SQL。
- `select_one()` 无结果返回 `None`，单列结果返回标量，多列结果返回字典。
- `insert()` 默认返回影响行数；注解启用 `use_generated_keys=True` 后会读取驱动 `lastrowid` 并可写回参数对象。

## 注解 Mapper

```python
from pymybatis import Delete, Insert, Mapper, Select, Update


class UserMapper(Mapper):
    @Select("SELECT id, name FROM users WHERE id = #{id}")
    def find_by_id(self, id: int):
        pass

    @Select("SELECT id, name FROM users ORDER BY id")
    def find_all(self):
        pass

    @Insert("INSERT INTO users(name) VALUES (#{name})")
    def insert(self, name: str):
        pass

    @Update("UPDATE users SET name = #{name} WHERE id = #{id}")
    def update(self, id: int, name: str):
        pass

    @Delete("DELETE FROM users WHERE id = #{id}")
    def delete(self, id: int):
        pass
```

```python
with factory.open_session() as session:
    mapper = session.get_mapper(UserMapper)
    user = mapper.find_by_id(1)
    users = mapper.find_all()
```

当前代理使用方法命名判断单条查询：`find_by_*`、`get_by_*` 和 `find_one` 调用 `select_one()`，其他 `@Select` 方法返回列表。`@ResultMap`/`result_type` 可完成列映射和对象构造，`@Options` 控制抓取提示、超时和 Session 缓存，`Annotated[T, Param("sql_name")]` 用于参数别名。建议使用 snake_case 命名并为接口契约写测试，完整参数见[使用说明书](使用说明书.md#注解逐项说明)。

## XML Mapper

配置：

```yaml
datasource:
  driver: sqlite
  database: ./demo.db

mapper_locations:
  - ./mappers/UserMapper.xml
```

XML：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<mapper namespace="app.mappers.UserMapper">
  <resultMap id="UserMap" type="User">
    <id column="id" property="id"/>
    <result column="user_name" property="name"/>
  </resultMap>

  <select id="findById" resultMap="UserMap">
    SELECT id, user_name FROM users WHERE id = #{id}
  </select>

  <select id="search">
    SELECT id, user_name FROM users
    <where>
      <if test="name != null">AND user_name = #{name}</if>
    </where>
    ORDER BY id
  </select>

  <select id="searchWithTrim">
    SELECT id, user_name FROM users
    <trim prefix="WHERE" prefixOverrides="AND |OR ">
      <if test="name != null">AND user_name = #{name}</if>
      <if test="id != null">OR id = #{id}</if>
    </trim>
    ORDER BY id
  </select>
</mapper>
```

```python
from pymybatis import Configuration, SqlSessionFactory

configuration = Configuration()
configuration.load_config_file("./mybatis.yml")

with SqlSessionFactory(configuration) as factory:
    with factory.open_session() as session:
        user = session.select_one(
            "app.mappers.UserMapper.findById",
            {"id": 1},
        )
```

动态标签支持 `if`、`where`、`foreach`、`choose/when/otherwise`、`set` 和 `trim`。`trim.prefixOverrides`/`suffixOverrides` 使用 `|` 分隔多个候选项，匹配时忽略大小写并只剥离开头/结尾，例如上例会生成 `WHERE user_name = ?`，不会留下多余的 `AND`。

## 事务

```python
with factory.open_session() as session:
    with session.transaction(
        isolation_level="READ_COMMITTED",
        propagation="REQUIRED",
    ):
        session.insert(
            "INSERT INTO users(name) VALUES (#{name})",
            {"name": "Bob"},
        )
        session.update(
            "UPDATE counters SET value = value + 1 WHERE name = #{name}",
            {"name": "users"},
        )
```

上下文正常退出时提交，异常时回滚。`propagation` 可省略，默认是 `REQUIRED`；当前只实现这一种传播方式，传 `REQUIRES_NEW`、`NESTED` 等值会抛 `NotImplementedError`。嵌套事务中任何内层失败都会把外层标记为 rollback-only；即使捕获内层异常，外层也不能提交。

事务外的单次写操作会自动提交。Session 关闭或连接归还前会回滚未提交状态，防止污染后续借用者。

参数值始终使用 `#{...}` 绑定。启用注入检测时，`"user-created"` 这类普通连字符文本是合法值；检测器只在符合 SQL 注释语境时拦截 `--`、`#` 或 `/* ... */`。检测仍是附加防线，不能代替参数绑定。

## 分页

页码分页：

```python
page = session.select_pagination(
    "SELECT id, name FROM users ORDER BY id",
    page_num=1,
    page_size=20,
)
# {"total": ..., "page_num": 1, "page_size": 20, "data": [...]}
```

游标分页：

```python
page = session.select_cursor(
    "SELECT id, name FROM users",
    cursor_key="id",
    cursor_value=None,
    page_size=100,
)
# {"data": [...], "next_cursor": ..., "page_size": 100}
```

`cursor_key` 只接受合法字段标识符。页码偏移超过 `pagination.max_offset` 时会拒绝执行，避免无界大偏移查询。

## 配置参考

```yaml
datasource:
  driver: ${DB_DRIVER:sqlite}
  database: ${DB_DATABASE:./demo.db}
  host: ${DB_HOST:localhost}
  port: ${DB_PORT:3306}
  username: ${DB_USERNAME:}
  password: ${DB_PASSWORD:}

pool:
  min_size: 1
  max_size: 10
  max_idle: 60
  wait_timeout: 5
  validation_interval: 60
  leak_detection_enabled: true
  leak_timeout: 30
  circuit_breaker:
    enabled: false
    failure_threshold: 3
    recovery_timeout: 60
    success_threshold: 3

transaction:
  isolation: READ_COMMITTED
  fetch_size: 100
  timeout: 30

cache:
  enabled: true
  type: lru
  size: 1024
  ttl: 300

security:
  sql_injection_detection: true
  ast_validation_enabled: false
  sensitive_data_masking: false
  access_control_enabled: false
  log_masking_enabled: true
  block_ddl: true
  allow_raw_params: false
  allowed_tables: []
  allowed_columns: []

performance:
  sql_precompile_cache: true
  result_map_cache: true
  lazy_load_mappers: true

batch:
  max_size: 1000
  split_size: 100

pagination:
  max_offset: 10000
```

`${ENV}` 和 `${ENV:default}` 在 YAML/JSON 值中递归解析。完整占位符会保留布尔、数字和 null 类型；必填环境变量缺失时会报错。

## 多数据源的实际用法

`Configuration` 可以保存 `datasources` 和 `default_datasource`，但一个 `SqlSessionFactory` 只会为默认数据源创建一个池，`open_session()` 当前不接受数据源名称。

需要读写库或多租户时，为每个数据源创建独立工厂：

```python
write_factory = build_session_factory({
    "datasource": write_config,
    "pool": pool_config,
})
read_factory = build_session_factory({
    "datasource": read_config,
    "pool": pool_config,
})
```

由应用服务层明确路由，并在退出时分别关闭。不要使用文档之外的 `open_session(datasource="read")`，当前接口不支持该参数。

## 缓存和扩展边界

- `cache.enabled` 控制每个 Session 自己的查询缓存。
- 当前 Session 写入成功会清空该 Session 查询缓存。
- `GLOBAL_SECOND_LEVEL_CACHE`、Redis 二级缓存类已提供，但不会仅靠 YAML 自动接入 Session CRUD。
- `Configuration.register_interceptor()` 会记录拦截器，但 Session 当前不自动构建拦截器链。
- `MetricsCollector` 可独立使用，但 CRUD 当前不自动记录指标。
- 生产接入这些扩展时，应在应用层显式封装并增加一致性、失效和故障测试。

## 与 SpringPy 内嵌 ORM 保持一致

SpringPy 内嵌副本位于 `spring.orm.pymybatis`。核心 API 和行为与独立 `pymybatis` 一致，Spring 额外提供 Mapper 扫描、Bean 注册、Session 生命周期管理和 `@Transactional` 会话绑定。

在工作区根目录运行一致性测试：

```bash
python -m pytest -q tests/test_orm_contract.py
```

## 生产检查

- 针对实际数据库版本测试 CRUD、隔离级别、断连、主从切换和连接池耗尽。
- 使用迁移工具管理 DDL，运行账号保持最小权限。
- 密码从密钥管理系统注入，不写入仓库或日志。
- 保持 `block_ddl: true`、`allow_raw_params: false`，所有值使用 `#{...}`。
- 评估 `进程数 x max_size`，给数据库运维连接预留空间。
- 为慢 SQL、池等待、事务回滚和泄漏告警接入真实监控。
- 不跨线程、请求或协程长期共享 `SqlSession`。
- 关闭所有 `SqlSessionFactory`，确保池和后台检测线程退出。
- 锁定依赖、扫描漏洞、生成 SBOM，并验证备份恢复。

## 文档

- [详细使用说明书](使用说明书.md)
- [XML Mapper 示例](examples/mappers/UserMapper.xml)
- [SpringPy 内嵌用法](../springboot/使用说明书.md)

## License

MIT License
