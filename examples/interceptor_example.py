"""
拦截器插件示例
"""

from pymybatis.interceptor import Interceptor, Invocation
from pymybatis.configuration import Configuration


class PerformanceInterceptor(Interceptor):
    """性能监控拦截器"""
    
    def intercept(self, invocation: Invocation):
        """
        拦截SQL执行，记录执行时间
        
        Args:
            invocation: 调用信息
            
        Returns:
            原始返回值
        """
        import time
        
        start_time = time.time()
        try:
            # 执行原方法
            result = invocation.proceed()
            return result
        finally:
            # 计算执行时间
            elapsed_time = time.time() - start_time
            print(f"[Performance] SQL执行耗时: {elapsed_time:.4f}秒")
    
    def plugin(self, target):
        """
        包装目标对象
        
        Args:
            target: 目标对象
            
        Returns:
            包装后的对象
        """
        return self.wrap(target)


class SqlLoggingInterceptor(Interceptor):
    """SQL日志记录拦截器"""
    
    def intercept(self, invocation: Invocation):
        """
        拦截SQL执行，记录SQL语句和参数
        
        Args:
            invocation: 调用信息
            
        Returns:
            原始返回值
        """
        # 获取SQL和参数
        sql = invocation.get_sql()
        params = invocation.get_params()
        
        print(f"[SQL] 执行语句: {sql}")
        print(f"[SQL] 参数: {params}")
        
        # 执行原方法
        result = invocation.proceed()
        
        print(f"[SQL] 结果数量: {len(result) if result else 0}")
        
        return result
    
    def plugin(self, target):
        """
        包装目标对象
        
        Args:
            target: 目标对象
            
        Returns:
            包装后的对象
        """
        return self.wrap(target)


class SecurityInterceptor(Interceptor):
    """安全检查拦截器"""
    
    def intercept(self, invocation: Invocation):
        """
        拦截SQL执行，进行安全检查
        
        Args:
            invocation: 调用信息
            
        Returns:
            原始返回值
        """
        from pymybatis.security import SqlInjectionDetector
        
        sql = invocation.get_sql()
        detector = SqlInjectionDetector()
        
        # 检测SQL注入风险
        risk_level = detector.detect(sql)
        if risk_level > detector.RISK_LEVEL_NONE:
            print(f"[Security] 检测到SQL注入风险，级别: {risk_level}")
            
            if risk_level >= detector.RISK_LEVEL_HIGH:
                raise SecurityError(f"检测到高风险SQL注入: {sql}")
        
        return invocation.proceed()
    
    def plugin(self, target):
        """
        包装目标对象
        
        Args:
            target: 目标对象
            
        Returns:
            包装后的对象
        """
        return self.wrap(target)


def main():
    """拦截器示例入口"""
    from pymybatis import build_session_factory
    
    # 配置
    config = {
        'dialect': 'mysql',
        'datasources': {
            'default': {
                'host': 'localhost',
                'port': 3306,
                'user': 'root',
                'password': 'password',
                'database': 'example_db'
            }
        },
        'mapper_locations': [
            'examples/mappers/UserMapper.xml'
        ]
    }
    
    # 构建会话工厂
    session_factory = build_session_factory(config)
    
    # 注册拦截器
    session_factory.add_interceptor(PerformanceInterceptor())
    session_factory.add_interceptor(SqlLoggingInterceptor())
    session_factory.add_interceptor(SecurityInterceptor())
    
    # 使用会话
    with session_factory.open_session() as sql_session:
        print("执行用户查询...")
        result = sql_session.execute('examples.mappers.UserMapper.findAll')
        print(f"查询完成，共 {len(result)} 条记录")


if __name__ == '__main__':
    main()
