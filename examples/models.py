"""
示例数据模型
"""

import datetime


class User:
    """用户模型"""
    
    def __init__(self, id: int = None, username: str = None, password: str = None, 
                 email: str = None, phone: str = None, idCard: str = None,
                 createdAt: str = None, updatedAt: str = None):
        self.id = id
        self.username = username
        self.password = password
        self.email = email
        self.phone = phone
        self.idCard = idCard
        self.createdAt = createdAt
        self.updatedAt = updatedAt
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'password': self.password,
            'email': self.email,
            'phone': self.phone,
            'idCard': self.idCard,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt
        }
    
    def __repr__(self) -> str:
        return f"<User id={self.id}, username={self.username}>"


class Product:
    """商品模型"""
    
    def __init__(self, id: int = None, name: str = None, price: float = None,
                 stock: int = None, category: str = None, description: str = None,
                 createdAt: str = None, updatedAt: str = None):
        self.id = id
        self.name = name
        self.price = price
        self.stock = stock
        self.category = category
        self.description = description
        self.createdAt = createdAt
        self.updatedAt = updatedAt
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'price': self.price,
            'stock': self.stock,
            'category': self.category,
            'description': self.description,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt
        }
    
    def __repr__(self) -> str:
        return f"<Product id={self.id}, name={self.name}, price={self.price}>"


class Order:
    """订单模型"""
    
    def __init__(self, id: int = None, userId: int = None, productId: int = None,
                 quantity: int = None, totalPrice: float = None, status: int = None,
                 createdAt: str = None, updatedAt: str = None):
        self.id = id
        self.userId = userId
        self.productId = productId
        self.quantity = quantity
        self.totalPrice = totalPrice
        self.status = status
        self.createdAt = createdAt
        self.updatedAt = updatedAt
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'userId': self.userId,
            'productId': self.productId,
            'quantity': self.quantity,
            'totalPrice': self.totalPrice,
            'status': self.status,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt
        }
    
    def __repr__(self) -> str:
        return f"<Order id={self.id}, userId={self.userId}, status={self.status}>"
