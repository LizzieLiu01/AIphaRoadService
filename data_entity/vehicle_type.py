import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
# 定义基类
Base = declarative_base()

# 定义数据模型
class VehicleTypeModel(Base):
    __tablename__ = 'dim_st_vehicle_type'
    id  =Column(Integer, primary_key=True)
    vehicle_type_id=Column(String(50))
    vehicle_name=Column(String(100))
    vehicle_model=Column(String(100))
    vehicle_brand=Column(String(100))
    vehicle_type=Column(String(50))
    insert_time=Column(Integer)
    update_time =Column(Integer)
    is_delete =Column(Integer)
    create_time= Column(DateTime)
    modify_time= Column(DateTime)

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


class VehicleTypeModelManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_vehicle_type_data(self, limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(VehicleTypeModel)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def  vehicle_type_group(self):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(
                VehicleTypeModel.vehicle_brand,
                VehicleTypeModel.vehicle_type
                ).group_by(VehicleTypeModel.vehicle_type,VehicleTypeModel.vehicle_brand)
            return query.all()
        finally:
            session.close()

    def vehicle_type_data_query(self, VehicleTypeModel, filters: dict = None,fields: list = None, limit: int = 10, offset: int = 0):

        filters = filters or {}

        session = self.Session()
        try:
            if fields:
                # 动态获取字段对象
                columns = [getattr(VehicleTypeModel, f) for f in fields]
                query = session.query(*columns)
            else:
                # 查询整个表
                query = session.query(VehicleTypeModel)
            # 动态添加过滤条件
            for field, value in filters.items():
                col = getattr(VehicleTypeModel, field, None)
                if  value is  None:
                    query = query.filter(col == value)  # 其他字段的等于过滤条件

            # 打印生成的 SQL 查询语句，调试用
            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

