"""
PyMyBatis XML映射文件解析器

解析MyBatis风格的XML映射文件，支持：
- select/insert/update/delete标签
- resultMap标签
- sql片段
- 动态SQL标签
"""

import os
import re
from xml.etree import ElementTree as ET
from typing import Dict, List, Optional


class MappedStatement:
    """
    映射语句

    封装XML中定义的SQL语句及其配置
    """

    def __init__(self, id: str, sql_type: str, sql: str, result_map: Optional[str] = None,
                 parameter_type: Optional[str] = None, result_type: Optional[str] = None,
                 fetch_size: Optional[int] = None, timeout: Optional[int] = None):
        """
        初始化映射语句

        Args:
            id: 语句ID
            sql_type: SQL类型（SELECT/INSERT/UPDATE/DELETE）
            sql: SQL语句
            result_map: 结果映射ID
            parameter_type: 参数类型
            result_type: 结果类型
            fetch_size: 抓取大小
            timeout: 超时时间
        """
        self.id = id
        self.sql_type = sql_type.upper()
        self.sql = sql
        self.result_map = result_map
        self.parameter_type = parameter_type
        self.result_type = result_type
        self.fetch_size = fetch_size
        self.timeout = timeout

    def __repr__(self) -> str:
        return f"<MappedStatement id={self.id}, type={self.sql_type}>"


class ResultMap:
    """
    结果映射

    定义数据库列到Java对象属性的映射关系
    """

    def __init__(self, id: str, type: str):
        """
        初始化结果映射

        Args:
            id: 结果映射ID
            type: 目标类型
        """
        self.id = id
        self.type = type
        self.mappings: Dict[str, str] = {}  # column -> property

    def add_mapping(self, column: str, property: str) -> None:
        """
        添加列映射

        Args:
            column: 数据库列名
            property: 对象属性名
        """
        self.mappings[column] = property

    def get_property(self, column: str) -> Optional[str]:
        """
        获取列对应的属性名

        Args:
            column: 数据库列名

        Returns:
            对象属性名，未找到返回None
        """
        return self.mappings.get(column)

    def __repr__(self) -> str:
        return f"<ResultMap id={self.id}, type={self.type}, mappings={self.mappings}>"


class SqlFragment:
    """
    SQL片段

    可复用的SQL片段
    """

    def __init__(self, id: str, sql: str):
        """
        初始化SQL片段

        Args:
            id: 片段ID
            sql: SQL内容
        """
        self.id = id
        self.sql = sql

    def __repr__(self) -> str:
        return f"<SqlFragment id={self.id}>"


class XmlParser:
    """
    XML映射文件解析器

    解析MyBatis风格的XML映射文件
    """

    def __init__(self):
        """初始化XML解析器"""
        self.mapped_statements: Dict[str, MappedStatement] = {}
        self.result_maps: Dict[str, ResultMap] = {}
        self.sql_fragments: Dict[str, SqlFragment] = {}
        self.namespace: Optional[str] = None

    def parse(self, file_path: str) -> Dict[str, MappedStatement]:
        """
        解析XML文件（兼容接口）

        Args:
            file_path: XML文件路径

        Returns:
            映射语句字典

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: XML格式错误
        """
        self.parse_file(file_path)
        return self.mapped_statements

    def parse_file(self, file_path: str) -> None:
        """
        解析XML文件

        Args:
            file_path: XML文件路径

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: XML格式错误
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"XML文件不存在: {file_path}")

        try:
            tree = ET.parse(file_path)
            root = tree.getroot()

            # 解析namespace
            self.namespace = root.get('namespace', '')

            # 解析各个标签
            for child in root:
                self._parse_element(child)

            # 替换SQL片段引用
            self._replace_sql_fragments()

        except ET.ParseError as e:
            raise ValueError(f"XML解析错误: {e}")

    def parse_string(self, xml_string: str) -> None:
        """
        解析XML字符串

        Args:
            xml_string: XML字符串
        """
        root = ET.fromstring(xml_string)

        # 解析namespace
        self.namespace = root.get('namespace', '')

        # 解析各个标签
        for child in root:
            self._parse_element(child)

        # 替换SQL片段引用
        self._replace_sql_fragments()

    def _parse_element(self, element: ET.Element) -> None:
        """
        解析单个元素

        Args:
            element: XML元素
        """
        tag_name = element.tag

        if tag_name == 'select':
            self._parse_select(element)
        elif tag_name == 'insert':
            self._parse_insert(element)
        elif tag_name == 'update':
            self._parse_update(element)
        elif tag_name == 'delete':
            self._parse_delete(element)
        elif tag_name == 'resultMap':
            self._parse_result_map(element)
        elif tag_name == 'sql':
            self._parse_sql(element)

    def _parse_select(self, element: ET.Element) -> None:
        """
        解析<select>标签

        Args:
            element: select元素
        """
        statement_id = element.get('id', '')
        result_map = element.get('resultMap')
        result_type = element.get('resultType')
        parameter_type = element.get('parameterType')
        fetch_size = element.get('fetchSize')
        timeout = element.get('timeout')

        sql = self._get_element_text(element)

        mapped_statement = MappedStatement(
            id=statement_id,
            sql_type='SELECT',
            sql=sql,
            result_map=result_map,
            parameter_type=parameter_type,
            result_type=result_type,
            fetch_size=int(fetch_size) if fetch_size else None,
            timeout=int(timeout) if timeout else None
        )

        self._add_mapped_statement(mapped_statement)

    def _parse_insert(self, element: ET.Element) -> None:
        """
        解析<insert>标签

        Args:
            element: insert元素
        """
        statement_id = element.get('id', '')
        parameter_type = element.get('parameterType')

        sql = self._get_element_text(element)

        mapped_statement = MappedStatement(
            id=statement_id,
            sql_type='INSERT',
            sql=sql,
            parameter_type=parameter_type
        )

        self._add_mapped_statement(mapped_statement)

    def _parse_update(self, element: ET.Element) -> None:
        """
        解析<update>标签

        Args:
            element: update元素
        """
        statement_id = element.get('id', '')
        parameter_type = element.get('parameterType')

        sql = self._get_element_text(element)

        mapped_statement = MappedStatement(
            id=statement_id,
            sql_type='UPDATE',
            sql=sql,
            parameter_type=parameter_type
        )

        self._add_mapped_statement(mapped_statement)

    def _parse_delete(self, element: ET.Element) -> None:
        """
        解析<delete>标签

        Args:
            element: delete元素
        """
        statement_id = element.get('id', '')
        parameter_type = element.get('parameterType')

        sql = self._get_element_text(element)

        mapped_statement = MappedStatement(
            id=statement_id,
            sql_type='DELETE',
            sql=sql,
            parameter_type=parameter_type
        )

        self._add_mapped_statement(mapped_statement)

    def _parse_result_map(self, element: ET.Element) -> None:
        """
        解析<resultMap>标签

        Args:
            element: resultMap元素
        """
        result_map_id = element.get('id', '')
        result_type = element.get('type', '')

        result_map = ResultMap(id=result_map_id, type=result_type)

        # 解析子标签
        for child in element:
            if child.tag == 'id':
                column = child.get('column', '')
                property = child.get('property', '')
                result_map.add_mapping(column, property)
            elif child.tag == 'result':
                column = child.get('column', '')
                property = child.get('property', '')
                result_map.add_mapping(column, property)

        self.result_maps[result_map_id] = result_map
        # 同时存储带namespace的key（但只存一份实例）
        if self.namespace:
            namespaced_id = f"{self.namespace}.{result_map_id}"
            self.result_maps[namespaced_id] = result_map

    def _parse_sql(self, element: ET.Element) -> None:
        """
        解析<sql>标签

        Args:
            element: sql元素
        """
        sql_id = element.get('id', '')
        sql = self._get_element_text(element)

        sql_fragment = SqlFragment(id=sql_id, sql=sql)
        key = f"{self.namespace}.{sql_id}" if self.namespace else sql_id
        self.sql_fragments[key] = sql_fragment

    def _get_element_text(self, element: ET.Element) -> str:
        """
        获取元素的文本内容（包括子元素）

        Args:
            element: XML元素

        Returns:
            文本内容（保留原始XML标签）
        """
        # 使用ET.tostring获取完整内容，然后提取标签内部的部分
        full_str = ET.tostring(element, encoding='unicode')
        # 移除开始和结束标签，只保留内部内容
        # 匹配 <tag ...> 开始标签
        start_tag_end = full_str.find('>') + 1
        # 匹配 </tag> 结束标签
        end_tag_start = full_str.rfind('</')
        if end_tag_start == -1:
            # 自闭合标签
            return ''
        inner_content = full_str[start_tag_end:end_tag_start]
        
        # 将XML实体编码转换回原始字符
        inner_content = inner_content.replace('&gt;', '>')
        inner_content = inner_content.replace('&lt;', '<')
        inner_content = inner_content.replace('&amp;', '&')
        inner_content = inner_content.replace('&quot;', '"')
        inner_content = inner_content.replace('&apos;', "'")
        
        return inner_content.strip()

    def _add_mapped_statement(self, statement: MappedStatement) -> None:
        """
        添加映射语句

        Args:
            statement: 映射语句
        """
        key = f"{self.namespace}.{statement.id}" if self.namespace else statement.id
        self.mapped_statements[key] = statement

    def _replace_sql_fragments(self) -> None:
        """
        替换SQL片段引用

        将<include refid="xxx"/>替换为对应的SQL片段
        """
        for key, statement in self.mapped_statements.items():
            # 查找<include refid="xxx"/>标签
            include_pattern = re.compile(r'<include\s+refid=["\']([^"\']+)["\']\s*/?>')
            matches = include_pattern.findall(statement.sql)

            for match in matches:
                if match in self.sql_fragments:
                    sql_fragment = self.sql_fragments[match]
                    statement.sql = include_pattern.sub(sql_fragment.sql, statement.sql, count=1)
                elif f"{self.namespace}.{match}" in self.sql_fragments:
                    sql_fragment = self.sql_fragments[f"{self.namespace}.{match}"]
                    statement.sql = include_pattern.sub(sql_fragment.sql, statement.sql, count=1)

    def get_mapped_statement(self, id: str) -> Optional[MappedStatement]:
        """
        获取映射语句

        Args:
            id: 语句ID

        Returns:
            映射语句，未找到返回None
        """
        return self.mapped_statements.get(id)

    def get_result_map(self, id: str) -> Optional[ResultMap]:
        """
        获取结果映射

        Args:
            id: 结果映射ID

        Returns:
            结果映射，未找到返回None
        """
        return self.result_maps.get(id)

    def get_all_mapped_statements(self) -> List[MappedStatement]:
        """
        获取所有映射语句

        Returns:
            映射语句列表
        """
        return list(self.mapped_statements.values())

    def get_all_result_maps(self) -> List[ResultMap]:
        """
        获取所有结果映射

        Returns:
            结果映射列表
        """
        # 使用id()去重，因为同一个对象可能有多个key
        seen = set()
        unique_maps = []
        for rm in self.result_maps.values():
            if id(rm) not in seen:
                seen.add(id(rm))
                unique_maps.append(rm)
        return unique_maps

    def get_namespace(self) -> Optional[str]:
        """
        获取命名空间

        Returns:
            命名空间
        """
        return self.namespace
