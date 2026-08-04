"""
订单Mapper（注解方式）
"""

from pymybatis.mapper import Mapper
from pymybatis.annotations import Select, Insert, Update, Delete, ResultMap, Result


@ResultMap(id='OrderResultMap', type='Order', results=[
    Result(column='id', property='id'),
    Result(column='user_id', property='userId'),
    Result(column='product_id', property='productId'),
    Result(column='quantity', property='quantity'),
    Result(column='total_price', property='totalPrice'),
    Result(column='status', property='status'),
    Result(column='created_at', property='createdAt'),
    Result(column='updated_at', property='updatedAt'),
])
class OrderMapper(Mapper):
    """订单Mapper接口"""
    
    @Select(value="""
        SELECT id, user_id, product_id, quantity, total_price, status, created_at, updated_at
        FROM orders
        WHERE id = #{id}
    """, result_map='OrderResultMap')
    def findById(self, id: int):
        """根据ID查询订单"""
        pass
    
    @Select(value="""
        SELECT id, user_id, product_id, quantity, total_price, status, created_at, updated_at
        FROM orders
        WHERE user_id = #{userId}
        ORDER BY created_at DESC
    """, result_map='OrderResultMap')
    def findByUserId(self, userId: int):
        """根据用户ID查询订单"""
        pass
    
    @Select(value="""
        SELECT id, user_id, product_id, quantity, total_price, status, created_at, updated_at
        FROM orders
        <where>
            <if test="status != null">AND status = #{status}</if>
            <if test="startDate != null">AND created_at >= #{startDate}</if>
            <if test="endDate != null">AND created_at <= #{endDate}</if>
        </where>
        ORDER BY created_at DESC
    """, result_map='OrderResultMap')
    def findByCondition(self, status: Optional[int] = None, startDate: Optional[str] = None, endDate: Optional[str] = None):
        """根据条件查询订单"""
        pass
    
    @Insert(value="""
        INSERT INTO orders (user_id, product_id, quantity, total_price, status, created_at, updated_at)
        VALUES (#{userId}, #{productId}, #{quantity}, #{totalPrice}, #{status}, #{createdAt}, #{updatedAt})
    """, use_generated_keys=True, key_property='id')
    def insert(self, userId: int, productId: int, quantity: int, totalPrice: float, status: int, createdAt: str, updatedAt: str):
        """插入订单"""
        pass
    
    @Update(value="""
        UPDATE orders
        <set>
            <if test="status != null">status = #{status},</if>
            <if test="totalPrice != null">total_price = #{totalPrice},</if>
            updated_at = #{updatedAt}
        </set>
        WHERE id = #{id}
    """)
    def update(self, id: int, status: Optional[int] = None, totalPrice: Optional[float] = None, updatedAt: str = None):
        """更新订单"""
        pass
    
    @Delete(value="DELETE FROM orders WHERE id = #{id}")
    def delete(self, id: int):
        """删除订单"""
        pass
    
    @Select(value="SELECT COUNT(*) FROM orders WHERE user_id = #{userId}")
    def countByUserId(self, userId: int):
        """统计用户订单数量"""
        pass
