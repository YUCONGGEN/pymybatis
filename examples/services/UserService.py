"""
用户服务层（完整CRUD示例）
"""

from typing import List, Optional, Dict
from examples.models import User
from pymybatis.core import SqlSession
from pymybatis.security import SensitiveDataMasker


class UserService:
    """用户服务"""
    
    def __init__(self, sql_session: SqlSession):
        """
        初始化用户服务
        
        Args:
            sql_session: SqlSession实例
        """
        self.sql_session = sql_session
        self.masker = SensitiveDataMasker()
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        根据ID获取用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户对象，未找到返回None
        """
        result = self.sql_session.execute(
            'examples.mappers.UserMapper.findById',
            {'id': user_id}
        )
        
        if result and len(result) > 0:
            # 脱敏处理敏感字段
            user_data = self.masker.mask_dict(result[0])
            return User(**user_data)
        
        return None
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户
        
        Args:
            username: 用户名
            
        Returns:
            用户对象，未找到返回None
        """
        result = self.sql_session.execute(
            'examples.mappers.UserMapper.findByCondition',
            {'username': username}
        )
        
        if result and len(result) > 0:
            user_data = self.masker.mask_dict(result[0])
            return User(**user_data)
        
        return None
    
    def list_users(self, condition: Optional[Dict] = None) -> List[User]:
        """
        列表查询用户
        
        Args:
            condition: 查询条件
            
        Returns:
            用户列表
        """
        condition = condition or {}
        result = self.sql_session.execute(
            'examples.mappers.UserMapper.findByCondition',
            condition
        )
        
        users = []
        for user_data in result:
            # 脱敏处理敏感字段
            masked_data = self.masker.mask_dict(user_data)
            users.append(User(**masked_data))
        
        return users
    
    def list_users_pagination(self, page_num: int = 1, page_size: int = 10, 
                             username: Optional[str] = None) -> Dict:
        """
        分页查询用户
        
        Args:
            page_num: 页码
            page_size: 每页条数
            username: 用户名（可选）
            
        Returns:
            分页结果
        """
        # 执行分页查询
        result = self.sql_session.select_pagination(
            """
            SELECT id, username, password, email, phone, id_card, created_at, updated_at
            FROM users
            <where>
                <if test="username != null and username != ''">
                    AND username LIKE CONCAT('%', #{username}, '%')
                </if>
            </where>
            ORDER BY created_at DESC
            """,
            {'username': username} if username else None,
            page_num,
            page_size
        )
        
        # 脱敏处理
        for user_data in result['data']:
            self.masker.mask_dict(user_data)
        
        return result
    
    def create_user(self, user: User) -> int:
        """
        创建用户
        
        Args:
            user: 用户对象
            
        Returns:
            新创建用户的ID
        """
        # 开始事务
        self.sql_session.begin_transaction()
        
        try:
            user_id = self.sql_session.execute(
                'examples.mappers.UserMapper.insert',
                user.to_dict()
            )
            
            self.sql_session.commit()
            return user_id
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def batch_create_users(self, users: List[User]) -> int:
        """
        批量创建用户
        
        Args:
            users: 用户列表
            
        Returns:
            创建的用户数量
        """
        user_dicts = [u.to_dict() for u in users]
        
        # 使用批量插入优化性能
        result = self.sql_session.execute(
            'examples.mappers.UserMapper.batchInsert',
            {'users': user_dicts}
        )
        
        return result
    
    def update_user(self, user: User) -> int:
        """
        更新用户
        
        Args:
            user: 用户对象（必须包含id）
            
        Returns:
            更新的行数
        """
        if user.id is None:
            raise ValueError("用户ID不能为空")
        
        self.sql_session.begin_transaction()
        
        try:
            rows_updated = self.sql_session.execute(
                'examples.mappers.UserMapper.update',
                user.to_dict()
            )
            
            self.sql_session.commit()
            return rows_updated
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def delete_user(self, user_id: int) -> int:
        """
        删除用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除的行数
        """
        self.sql_session.begin_transaction()
        
        try:
            rows_deleted = self.sql_session.execute(
                'examples.mappers.UserMapper.delete',
                {'id': user_id}
            )
            
            self.sql_session.commit()
            return rows_deleted
        
        except Exception as e:
            self.sql_session.rollback()
            raise e
    
    def batch_delete_users(self, user_ids: List[int]) -> int:
        """
        批量删除用户
        
        Args:
            user_ids: 用户ID列表
            
        Returns:
            删除的行数
        """
        rows_deleted = self.sql_session.execute(
            'examples.mappers.UserMapper.batchDelete',
            {'ids': user_ids}
        )
        
        return rows_deleted
    
    def count_users(self, username: Optional[str] = None) -> int:
        """
        统计用户数量
        
        Args:
            username: 用户名（可选）
            
        Returns:
            用户数量
        """
        result = self.sql_session.execute(
            'examples.mappers.UserMapper.count',
            {'username': username} if username else None
        )
        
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
        'mapper_locations': [
            'examples/mappers/UserMapper.xml'
        ],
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
        user_service = UserService(sql_session)
        
        # 创建用户示例
        user = User(
            username='testuser',
            password='password123',
            email='test@example.com',
            phone='13800138000',
            idCard='110101199001011234',
            createdAt='2024-01-01 00:00:00',
            updatedAt='2024-01-01 00:00:00'
        )
        
        user_id = user_service.create_user(user)
        print(f"创建用户成功，ID: {user_id}")
        
        # 查询用户示例
        found_user = user_service.get_user_by_id(user_id)
        print(f"查询用户: {found_user}")
        
        # 更新用户示例
        found_user.username = 'newname'
        rows_updated = user_service.update_user(found_user)
        print(f"更新用户，影响行数: {rows_updated}")
        
        # 分页查询示例
        pagination = user_service.list_users_pagination(page_num=1, page_size=10)
        print(f"分页结果: 总数={pagination['total']}, 当前页数量={len(pagination['data'])}")
        
        # 删除用户示例
        rows_deleted = user_service.delete_user(user_id)
        print(f"删除用户，影响行数: {rows_deleted}")


if __name__ == '__main__':
    main()
