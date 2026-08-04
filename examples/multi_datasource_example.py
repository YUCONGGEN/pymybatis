"""
多数据源配置示例
"""

from pymybatis import build_session_factory
from pymybatis.core import SqlSession


def main():
    """多数据源示例入口"""
    # 配置多数据源
    config = {
        'dialect': 'mysql',
        'datasources': {
            'default': {
                'host': 'localhost',
                'port': 3306,
                'user': 'root',
                'password': 'password',
                'database': 'example_db'
            },
            'read': {
                'host': 'localhost',
                'port': 3306,
                'user': 'read_user',
                'password': 'read_password',
                'database': 'example_db'
            },
            'analytics': {
                'dialect': 'postgresql',
                'host': 'localhost',
                'port': 5432,
                'user': 'analytics_user',
                'password': 'analytics_password',
                'database': 'analytics_db'
            }
        },
        'mapper_locations': [
            'examples/mappers/UserMapper.xml',
            'examples/mappers/ProductMapper.xml'
        ],
        'security': {
            'sql_injection_detection': True,
            'sensitive_data_masking': True
        },
        'cache': {
            'enabled': True,
            'type': 'lru',
            'max_size': 1000,
            'ttl': 300
        },
        'connection_pool': {
            'min_size': 5,
            'max_size': 20,
            'idle_timeout': 300,
            'validation_interval': 60
        }
    }
    
    # 构建会话工厂
    session_factory = build_session_factory(config)
    
    # 使用默认数据源
    with session_factory.open_session() as sql_session:
        print("使用默认数据源查询用户...")
        result = sql_session.execute('examples.mappers.UserMapper.findAll')
        print(f"用户数量: {len(result)}")
    
    # 使用只读数据源
    with session_factory.open_session(datasource='read') as sql_session:
        print("\n使用只读数据源查询商品...")
        result = sql_session.execute('examples.mappers.ProductMapper.findAll')
        print(f"商品数量: {len(result)}")
    
    # 使用分析数据源（PostgreSQL）
    with session_factory.open_session(datasource='analytics') as sql_session:
        print("\n使用分析数据源执行查询...")
        result = sql_session.execute('SELECT COUNT(*) FROM user_behavior')
        print(f"用户行为记录数: {result[0]['COUNT(*)']}")
    
    print("\n多数据源切换成功！")


if __name__ == '__main__':
    main()
