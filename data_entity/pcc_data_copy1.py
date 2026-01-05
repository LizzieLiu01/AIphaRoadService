import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
from sqlalchemy import Date, or_

# 定义基类
Base = declarative_base()


# 定义数据模型
class PCCDataCopyModel(Base):
    __tablename__ = 'protocol_21_pcc_data_copy1'
    id = Column(Integer, primary_key=True)

    device_id = Column(String)

    road_flag = Column(String(255))

    group_flag = Column(Integer)

    device_time = Column(Integer)

    device_date = Column(String(100))

    pcc_plan_speed1 = Column(Integer)

    pcc_plan_gear1 = Column(Integer)

    pcc_expect_oil_consumption = Column(Numeric(10, 6))

    pcc_expect_accpedal = Column(Integer)

    vehicle_speed = Column(Numeric(10, 6))

    gear_box_gear_position = Column(Integer)

    ins_fuelcon = Column(Numeric(10, 6))

    eng_speed = Column(Numeric(10, 6))

    eng_torque = Column(Integer)

    altitude = Column(Numeric(10, 6))

    lati = Column(Numeric(10, 6))
    longi = Column(Numeric(10, 6))

    heading = Column(Numeric(10, 6))
    positionoffset = Column(String(255))
    slopeoffset = Column(String(255))
    slope = Column(Numeric(10, 6))
    curva_r = Column(Numeric(10, 6))
    flag = Column(String(255))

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


class PCCDataCopyManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_vehicle_info_data(self, limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(PCCDataCopyModel)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def device_data_query(self, PCCDataCopyModel, filters: dict = None, group_by_fields: list = None, limit: int = None,
                          offset: int = 0, count_only: bool = False):
        filters = filters or {}

        session = self.Session()
        try:
            query = session.query(PCCDataCopyModel)  # Select all fields (you can specify columns as needed)

            # Apply filters
            for field, value in filters.items():
                col = getattr(PCCDataCopyModel, field, None)
                if col is not None:
                    if isinstance(value, (list, tuple, set)):
                        query = query.filter(col.in_(value))
                    else:
                        if field == 'device_date':
                            # 日期匹配
                            query = query.filter(
                                func.from_unixtime(PCCDataCopyModel.device_time / 1000).cast(Date) == value
                            )
                        else:
                            query = query.filter(col == value)
                # Ensure the column exists in the model
                #     query = query.filter(col == value)  # Apply filter based on the field and value
            query = query.filter(or_(PCCDataCopyModel.slope >= 1, PCCDataCopyModel.slope <= -1))
            # Add GROUP BY if group_by_fields is provided
            if group_by_fields:
                group_by_columns = [getattr(PCCDataCopyModel, field) for field in group_by_fields]
                query = query.group_by(*group_by_columns)

            # Apply ordering
            query = query.order_by(PCCDataCopyModel.device_time)  # Example ordering by device_time
            query = query.filter(PCCDataCopyModel.flag == "正常")

            if count_only:
                total_count = query.count()  # Get the total count
                return total_count

            # Debugging: Print the generated SQL
            print("Generated SQL:")
            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            # Apply limit and offset
            if limit is not None:
                query = query.offset(offset).limit(limit)

            result = query.all()

            return result
        finally:
            session.close()

    def get_max_min_values(self, PCCDataCopyModel, fields: list, filters: dict = None):
        """
        动态获取指定字段的最大值和最小值
        :param PCCDataModel: 数据模型类
        :param fields: 需要查询的字段名列表, 如 ['device_time', 'vehicle_speed']
        :param filters: 过滤条件 (可选)
        :return: 查询结果，包括字段的最大值和最小值
        """
        filters = filters or {}

        session = self.Session()
        try:
            # 动态构造 max 和 min 聚合查询
            select_columns = []
            for field in fields:
                field_column = getattr(PCCDataCopyModel, field, None)
                if field_column:
                    select_columns.append(func.max(field_column).label(f"max_{field}"))
                    select_columns.append(func.min(field_column).label(f"min_{field}"))
                else:
                    raise ValueError(f"Field {field} not found in the model")

            query = session.query(*select_columns)

            # 应用过滤条件
            for field, value in filters.items():
                col = getattr(PCCDataCopyModel, field, None)
                if col and value is not None:
                    query = query.filter(col == value)

            # Debugging: 打印生成的 SQL
            print("Generated SQL:")
            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))
            result = query.all()

            return result
        finally:
            session.close()
