"""
PyMyBatis - Python版MyBatis ORM框架

对标Java MyBatis，实现SQL与代码分离，支持XML映射文件和注解两种SQL编写方式。

核心特性：
- SQL注入防御（#{}预编译占位符 + AST验证）
- 敏感数据脱敏（手机号、身份证、密码等）
- 连接池管理（带熔断降级机制）
- SQL预编译缓存
- 动态SQL标签（if/where/foreach/choose/set/trim）
- 多数据源支持
- 事务管理
- 结果映射缓存
- 自定义类型处理器
- 拦截器插件机制
- Redis分布式二级缓存
- Prometheus监控指标

兼容数据库：MySQL、PostgreSQL、SQLite、Oracle
"""

from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ''

# 读取版本号
def read_version():
    version_path = os.path.join(os.path.dirname(__file__), 'pymybatis', 'version.py')
    with open(version_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('__version__'):
                return line.split('=')[1].strip().strip("'\"")
    return '1.0.0'

setup(
    name='pymybatis',
    version=read_version(),
    description='Python版MyBatis ORM框架，实现SQL与代码分离',
    long_description=read_readme(),
    long_description_content_type='text/markdown',
    author='PyMyBatis Team',
    author_email='dev@pymybatis.org',
    url='https://github.com/pymybatis/pymybatis',
    license='MIT',
    license_files=['LICENSE'],
    packages=find_packages(exclude=['tests', 'examples']),
    include_package_data=True,
    package_data={
        'pymybatis': ['*.py', '**/*.py'],
    },
    install_requires=[
        'pyyaml>=6.0.1',
        'dbutils>=3.0.0',
        'cryptography>=38.0.0',
        'bcrypt>=4.0.0',
    ],
    extras_require={
        'mysql': ['PyMySQL>=1.1.0'],
        'postgresql': ['psycopg2-binary>=2.9.0'],
        'oracle': ['cx-Oracle>=8.0.0'],
        'redis': ['redis>=5.0.0'],
        'ast': ['sqlglot>=18.0.0'],
        'dev': [
            'pytest>=7.0.0',
            'pytest-cov>=4.0.0',
            'flake8>=6.0.0',
            'black>=23.0.0',
            'redis>=5.0.0',
            'sqlglot>=18.0.0',
        ],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Database',
        'Topic :: Software Development :: Libraries :: Application Frameworks',
    ],
    keywords=['mybatis', 'orm', 'sql', 'database', 'python'],
    python_requires='>=3.8',
)
