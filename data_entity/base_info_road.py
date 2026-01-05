import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
# 定义基类
Base = declarative_base()


# 定义数据模型
class RoadDataModel(Base):
    __tablename__ = 'base_info_road'
    id = Column(Integer, primary_key=True)
    bir_gd_code=Column(String(255))
    bir_name=Column(String(255))
    bir_province=Column(String(255))
    bir_city=Column(String(255))

    bir_district=Column(String(255))
    bir_county=Column(String(255))
    bir_origin=Column(String(255))
    bir_destination=Column(String(255))
    bir_lon_lat=Column(Text())
    bir_creator=Column(String(255))
    bir_updator=Column(String(255))
    bir_create_time = Column(DateTime)

    bir_update_time = Column(DateTime)

    def to_dict(self):
        """将对象转换为字典"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            # 处理特殊类型
            if hasattr(value, 'isoformat'):  # 处理 datetime
                value = value.isoformat()
            elif hasattr(value, 'quantize'):  # 处理 Decimal
                value = float(value)
            result[column.name] = value
        return result

    def to_json(self):
        """将对象转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


class RoadDatabaseManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_road_data(self,  limit: int = None):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(RoadDataModel)
            if limit is not None:
                query = query.limit(limit)

            return query.all()
        finally:
            session.close()

    def road_data_query(self, RoadDataModel, filters: dict = None, limit: int = 10, off: int = 0):
        """
        通用查询方法，根据 filters 动态构建 SQLAlchemy 查询
        :param DeviceDataModel: ORM 模型
        :param filters: 字典形式的过滤条件，如 {"device_id": "1001", "status": "active"}
        :param limit: 查询条数
        :param off: 偏移量
        :return: 查询结果列表
        """
        filters = filters or {}
        # 定义需要相似查找的字段
        like_fields = ['bir_name']  # 您可以根据需要添加字段名
        session = self.Session()
        try:
            query = session.query(RoadDataModel)
            print(str(query.statement.compile(dialect=mysql.dialect())))
            # 动态添加过滤条件
            for field, value in filters.items():
                col = getattr(RoadDataModel, field, None)
                if col is not None and value is not None:
                    if field in like_fields:
                        # 相似查找（包含）
                        query = query.filter(col.like(f'%{value}%'))
                        print(f"应用相似查找: {field} LIKE '%{value}%'")
                    else:
                        # 精确匹配
                        query = query.filter(col == value)
                        print(f"应用精确匹配: {field} = {value}")
            print(str(query.statement))
            query = query.offset(off).limit(limit)
            return query.all()
        finally:
            session.close()

    def insert_road_data(self, road_data_dict):
        """
        插入一条新的道路数据
        :param road_data_dict: 一个字典，包含要插入的数据字段
        :return: 新插入数据的 ID
        """
        session = self.Session()
        try:
            # 创建 RoadDataModel 实例
            road_data = RoadDataModel(**road_data_dict)

            # 将实例添加到 session
            session.add(road_data)

            # 提交事务
            session.commit()

            # 返回新插入数据的 ID
            return road_data.id
        except Exception as e:
            session.rollback()  # 发生错误时回滚
            print(f"Error inserting data: {e}")
            return None
        finally:
            session.close()
    def update_road_data(self, filters: dict, update_fields: dict):
        """
        通用更新方法
        :param filters: 用于定位记录的条件，如 {"id": 1} 或 {"bir_gd_code": "12345"}
        :param update_fields: 要更新的字段，如 {"bir_name": "新名称"}
        :return: 影响的行数
        """
        if not filters:
            raise ValueError("更新操作必须提供过滤条件 filters")

        if not update_fields:
            raise ValueError("update_fields 不能为空")

        session = self.Session()
        try:
            query = session.query(RoadDataModel)

            # 添加过滤条件
            for field, value in filters.items():
                col = getattr(RoadDataModel, field, None)
                if col is not None:
                    query = query.filter(col == value)

            # 执行更新
            result = query.update(update_fields, synchronize_session=False)

            session.commit()
            return result  # 返回更新的行数
        except Exception as e:
            session.rollback()
            print(f"更新失败: {e}")
            return None
        finally:
            session.close()
