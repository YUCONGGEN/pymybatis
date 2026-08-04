"""
PyMyBatis映射器模块

实现Mapper接口的动态代理，支持XML和注解两种SQL定义方式
"""

import importlib
import inspect
from dataclasses import asdict, is_dataclass
from collections.abc import Mapping
from typing import Any, Dict, Type, Optional, Annotated, get_args, get_origin, get_type_hints

from ..annotations import Param


class Mapper:
    """
    Mapper基类

    所有Mapper接口都应继承此类
    """
    pass


class MapperProxy:
    """
    Mapper代理类

    实现动态代理，将Mapper接口方法调用转换为SQL执行
    """

    def __init__(self, mapper_class: Type, sql_session: Any):
        """
        初始化Mapper代理

        Args:
            mapper_class: Mapper类
            sql_session: SqlSession实例
        """
        self.mapper_class = mapper_class
        self.sql_session = sql_session
        self._register_result_maps()

    def _register_result_maps(self) -> None:
        namespace = f"{self.mapper_class.__module__}.{self.mapper_class.__name__}"
        for result_map in getattr(self.mapper_class, '__result_maps__', []):
            self.sql_session.result_maps[result_map.id] = result_map
            self.sql_session.result_maps[f"{namespace}.{result_map.id}"] = result_map

    def __getattr__(self, name: str):
        """
        获取属性

        Args:
            name: 属性名

        Returns:
            方法执行结果
        """
        method = getattr(self.mapper_class, name, None)

        if method is None or not callable(method):
            raise AttributeError(f"Mapper {self.mapper_class.__name__} 没有方法: {name}")

        def wrapper(*args, **kwargs):
            return self._execute_method(method, *args, **kwargs)

        return wrapper

    def _execute_method(self, method, *args, **kwargs):
        """
        执行方法

        Args:
            method: 方法对象
            args: 位置参数
            kwargs: 关键字参数

        Returns:
            执行结果
        """
        # 获取被装饰的原始方法
        wrapped_method = getattr(method, '__func__', method)
        
        # 获取方法注解（通过装饰器附加的属性）
        select_annotation = getattr(wrapped_method, 'select', None)
        insert_annotation = getattr(wrapped_method, 'insert', None)
        update_annotation = getattr(wrapped_method, 'update', None)
        delete_annotation = getattr(wrapped_method, 'delete', None)
        options = getattr(wrapped_method, 'options', None)
        transaction = getattr(
            wrapped_method,
            'transactional',
            getattr(self.mapper_class, 'transactional', None),
        )

        # 解析参数
        params = self._parse_params(method, args, kwargs)

        def execute():
            if options and options.flush_cache:
                self.sql_session.sql_cache.clear()

            if select_annotation:
                result_map = self._resolve_result_map(select_annotation.result_map)
                fetch_size = (
                    options.fetch_size if options and options.fetch_size is not None
                    else select_annotation.fetch_size
                )
                timeout = (
                    options.timeout if options and options.timeout is not None
                    else select_annotation.timeout
                )
                use_cache = options.use_cache if options else select_annotation.cache
                method_name = method.__name__
                single = (
                    method_name.startswith('find_by_')
                    or method_name.startswith('get_by_')
                    or method_name == 'find_one'
                )
                if single:
                    result = self.sql_session.select_one(
                        select_annotation.value,
                        params,
                        result_map=result_map,
                        use_cache=use_cache,
                        fetch_size=fetch_size,
                        timeout=timeout,
                    )
                else:
                    result = self.sql_session.select(
                        select_annotation.value,
                        params,
                        result_map=result_map,
                        use_cache=use_cache,
                        fetch_size=fetch_size,
                        timeout=timeout,
                    )
                return self._apply_result_type(result, select_annotation.result_type)

            timeout = options.timeout if options else None
            if insert_annotation:
                result = self.sql_session.insert(
                    insert_annotation.value,
                    params,
                    use_generated_keys=insert_annotation.use_generated_keys,
                    timeout=timeout,
                )
                if insert_annotation.use_generated_keys and insert_annotation.key_property:
                    self._assign_generated_key(
                        args, kwargs, insert_annotation.key_property, result
                    )
                return result
            if update_annotation:
                return self.sql_session.update(
                    update_annotation.value,
                    params,
                    timeout=timeout or update_annotation.timeout,
                )
            if delete_annotation:
                return self.sql_session.delete(
                    delete_annotation.value,
                    params,
                    timeout=timeout or delete_annotation.timeout,
                )

            namespace = self.mapper_class.__module__ + '.' + self.mapper_class.__name__
            return self.sql_session.execute(f"{namespace}.{method.__name__}", params)

        if transaction is None:
            return execute()
        if transaction.propagation != 'REQUIRED':
            raise NotImplementedError(
                f"暂不支持事务传播级别: {transaction.propagation}"
            )

        deferred = None
        deferred_traceback = None
        with self.sql_session.transaction(
            isolation_level=transaction.isolation,
            propagation=transaction.propagation,
        ):
            try:
                return execute()
            except Exception as exc:
                if not transaction.rollback_for or any(
                    isinstance(exc, exc_type) for exc_type in transaction.rollback_for
                ):
                    raise
                deferred = exc
                deferred_traceback = exc.__traceback__
        raise deferred.with_traceback(deferred_traceback)

    def _resolve_result_map(self, result_map: Any) -> Optional[str]:
        if result_map is None:
            return None
        if not isinstance(result_map, str):
            self.sql_session.result_maps[result_map.id] = result_map
            return result_map.id
        if result_map in self.sql_session.result_maps:
            return result_map
        namespaced = f"{self.mapper_class.__module__}.{self.mapper_class.__name__}.{result_map}"
        return namespaced if namespaced in self.sql_session.result_maps else result_map

    def _apply_result_type(self, result: Any, result_type: Any) -> Any:
        target_type = self._resolve_result_type(result_type)
        if target_type is None or result is None:
            return result
        if isinstance(result, list):
            return [self._construct_result(target_type, item) for item in result]
        return self._construct_result(target_type, result)

    def _resolve_result_type(self, result_type: Any) -> Optional[Type]:
        if result_type is None or result_type in ('dict', 'builtins.dict'):
            return None
        if isinstance(result_type, type):
            return result_type
        if not isinstance(result_type, str):
            raise TypeError("result_type 必须是类型或可导入的类型名称")
        if '.' in result_type:
            module_name, type_name = result_type.rsplit('.', 1)
            return getattr(importlib.import_module(module_name), type_name)
        module = importlib.import_module(self.mapper_class.__module__)
        return getattr(module, result_type)

    @staticmethod
    def _construct_result(target_type: Type, value: Any) -> Any:
        if isinstance(value, target_type):
            return value
        if not isinstance(value, Mapping):
            return target_type(value)
        try:
            return target_type(**value)
        except TypeError:
            instance = target_type()
            for key, item in value.items():
                setattr(instance, key, item)
            return instance

    @staticmethod
    def _assign_generated_key(args, kwargs, property_name: str, value: Any) -> None:
        for candidate in list(args) + list(kwargs.values()):
            if isinstance(candidate, dict):
                candidate[property_name] = value
                return
            if hasattr(candidate, '__dict__'):
                setattr(candidate, property_name, value)
                return

    def _parse_params(self, method, args, kwargs) -> Dict[str, Any]:
        """
        解析方法参数

        Args:
            method: 方法对象
            args: 位置参数
            kwargs: 关键字参数

        Returns:
            参数字典
        """
        params = {}

        # 获取方法签名
        sig = inspect.signature(method)
        parameters = list(sig.parameters.values())
        try:
            type_hints = get_type_hints(method, include_extras=True)
        except (NameError, TypeError):
            type_hints = {}

        # 处理位置参数，跳过第一个参数self（MapperProxy调用时不传递self）
        for i, arg in enumerate(args):
            param_index = i + 1  # 跳过self
            if param_index < len(parameters):
                parameter = parameters[param_index]
                annotation = type_hints.get(parameter.name, parameter.annotation)
                alias = self._parameter_alias(annotation, parameter.name)
                self._add_param(params, alias, arg)
                if alias != parameter.name:
                    params.setdefault(parameter.name, arg)

        # 处理关键字参数
        for key, value in kwargs.items():
            parameter = sig.parameters.get(key)
            annotation = type_hints.get(key, parameter.annotation) if parameter else None
            alias = self._parameter_alias(annotation, key)
            self._add_param(params, alias, value)
            if alias != key:
                params.setdefault(key, value)

        return params

    @staticmethod
    def _parameter_alias(annotation: Any, default: str) -> str:
        if isinstance(annotation, Param):
            return annotation.value
        if get_origin(annotation) is Annotated:
            for metadata in get_args(annotation)[1:]:
                if isinstance(metadata, Param):
                    return metadata.value
        return default

    @staticmethod
    def _add_param(params: Dict[str, Any], name: str, value: Any) -> None:
        """保留命名参数，同时为单对象参数提供可预测的字段展开。"""
        params[name] = value

        expanded = None
        if isinstance(value, Mapping):
            expanded = value
        elif is_dataclass(value) and not isinstance(value, type):
            expanded = asdict(value)
        elif hasattr(value, 'to_dict') and callable(value.to_dict):
            candidate = value.to_dict()
            if isinstance(candidate, Mapping):
                expanded = candidate
        elif hasattr(value, '__dict__'):
            expanded = {
                key: item for key, item in vars(value).items()
                if not key.startswith('_')
            }

        if expanded:
            for key, item in expanded.items():
                params.setdefault(str(key), item)


class MapperRegistry:
    """
    Mapper注册中心

    管理所有Mapper接口，支持懒加载
    """

    def __init__(self):
        """初始化Mapper注册中心"""
        self.mappers: Dict[str, Type] = {}

    def add_mapper(self, mapper_class: Type) -> None:
        """
        添加Mapper

        Args:
            mapper_class: Mapper类
        """
        key = f"{mapper_class.__module__}.{mapper_class.__name__}"
        self.mappers[key] = mapper_class

    def get_mapper(self, mapper_class: Type) -> Optional[Type]:
        """
        获取Mapper类

        Args:
            mapper_class: Mapper类

        Returns:
            Mapper类，未找到返回None
        """
        key = f"{mapper_class.__module__}.{mapper_class.__name__}"
        return self.mappers.get(key)

    def has_mapper(self, mapper_class: Type) -> bool:
        """
        检查Mapper是否已注册

        Args:
            mapper_class: Mapper类

        Returns:
            是否已注册
        """
        key = f"{mapper_class.__module__}.{mapper_class.__name__}"
        return key in self.mappers

    def get_all_mappers(self) -> Dict[str, Type]:
        """获取所有Mapper"""
        return self.mappers

    def clear(self) -> None:
        """清空所有Mapper"""
        self.mappers.clear()
