"""
PyMyBatis注解模块

提供SQL注解定义：@Select、@Insert、@Update、@Delete、@ResultMap、@Result
"""

from .annotations import (
    CacheNamespace,
    DataSource,
    Delete,
    Insert,
    Options,
    Param,
    Result,
    ResultMap,
    Select,
    Transactional,
    Update,
)

__all__ = [
    'Select', 'Insert', 'Update', 'Delete', 'ResultMap', 'Result',
    'Options', 'Param', 'CacheNamespace', 'DataSource', 'Transactional',
]
