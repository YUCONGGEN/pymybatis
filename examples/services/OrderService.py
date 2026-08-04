"""
订单服务层（注解方式完整CRUD示例）
"""

from typing import List, Optional, Dict
from examples.models import Order
from examples.mappers.OrderMapper import OrderMapper
from pymybatis.core import SqlSession


class OrderService:
    """订单服务"""
    
    def __init__(self, sql_session: SqlSession):
        """
        初始化订单服务
        
        Args:
            sql_session: SqlSession实例
        """
        self.sql_session = sql_session
        self.order_mapper = sql_session.get_mapper(OrderMapper)
    
    def get_order_by_id(self, order_id: int) -> Optional[Order]:
        """
        根据ID获取订单（使用注解Mapper）
        
        Args:
            order_id: 订单ID
            
        Returns:
            订单对象，未找到返回None
        """
        result = self.order_mapper.findById(order_id)
        
        if result and len(result) > 0:
            return Order(**result[0])
        
        return None
    
    def get_orders_by_user(self, user_id: int) -> List[Order]:
        """
        根据用户ID获取订单（使用注解Mapper）
        
        Args:
            user_id: 用户ID
            
        Returns:
            订单列表
        """
        result = self.order_mapper.findByUserId(user_id)
        
        orders = []
        for order_data in result:
            orders.append(Order(**order_data))
        
        return orders
    
    def get_orders_by_condition(self, status: Optional[int] = None, 
                               start_date: Optional[str] = None, 
                               end_date: Optional[str] = None) -> List[Order]:
        """
        根据条件获取订单（动态SQL示例）
        
        Args:
            status: 订单状态
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            订单列表
        """
        result = self.order_mapper.findByCondition(
            status=status,
            startDate=start_date,
            endDate=end_date
        )
        
        orders = []
        for order_data in result:
            orders.append(Order(**order_data))
        
        return orders
    
    def create_order(self, order: Order) -> int:
        """
        创建订单（使用注解Mapper）
        
        Args:
            order: 订单对象
            
        Returns:
            新创建订单的ID
        """
        self.sql_session.begin_transaction()
        
        try:
            order_id = self.order_mapper.insert(
                userId=order.userId,
                productId=order.productId,
                quantity=order.quantity,
                totalPrice=order.totalPrice,
                status=order.status,
                createdAt=order.createdAt,
                updatedAt=order.updatedAt
            )
            
            self.sql_session.commit()
            return order_id
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def update_order_status(self, order_id: int, status: int) -> int:
        """
        更新订单状态（使用注解Mapper）
        
        Args:
            order_id: 订单ID
            status: 新状态
            
        Returns:
            更新的行数
        """
        self.sql_session.begin_transaction()
        
        try:
            from datetime import datetime
            updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            rows_updated = self.order_mapper.update(
                id=order_id,
                status=status,
                updatedAt=updated_at
            )
            
            self.sql_session.commit()
            return rows_updated
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def delete_order(self, order_id: int) -> int:
        """
        删除订单（使用注解Mapper）
        
        Args:
            order_id: 订单ID
            
        Returns:
            删除的行数
        """
        self.sql_session.begin_transaction()
        
        try:
            rows_deleted = self.order_mapper.delete(order_id)
            
            self.sql_session.commit()
            return rows_deleted
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def count_orders_by_user(self, user_id: int) -> int:
        """
        统计用户订单数量（使用注解Mapper）
        
        Args:
            user_id: 用户ID
            
        Returns:
            订单数量
        """
        result = self.order_mapper.countByUserId(user_id)
        
        return result[0]['COUNT(*)'] if result and len(result) > 0 else 0


def main():
    """示例入口"""
    from pymybatis import build_session_factory
    
    # 配置数据源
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
        'security': {
            'sql_injection_detection': True,
            'sensitive_data_masking': True
        }
    }
    
    # 构建会话工厂
    session_factory = build_session_factory(config)
    
    # 获取会话
    with session_factory.open_session() as sql_session:
        # 创建服务
        order_service = OrderService(sql_session)
        
        # 创建订单示例
        order = Order(
            userId=1,
            productId=1001,
            quantity=2,
            totalPrice=99.98,
            status=1,
            createdAt='2024-01-01 00:00:00',
            updatedAt='2024-01-01 00:00:00'
        )
        
        order_id = order_service.create_order(order)
        print(f"创建订单成功，ID: {order_id}")
        
        # 查询订单示例
        found_order = order_service.get_order_by_id(order_id)
        print(f"查询订单: {found_order}")
        
        # 更新订单状态示例
        rows_updated = order_service.update_order_status(order_id, 2)
        print(f"更新订单状态，影响行数: {rows_updated}")
        
        # 统计订单数量示例
        count = order_service.count_orders_by_user(1)
        print(f"用户订单数量: {count}")
        
        # 删除订单示例
        rows_deleted = order_service.delete_order(order_id)
        print(f"删除订单，影响行数: {rows_deleted}")


if __name__ == '__main__':
    main()
