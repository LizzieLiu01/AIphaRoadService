import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
from sqlalchemy import func, Date, text, collate, and_
from data_entity.pcc_data import PCCDataModel
from sqlalchemy.orm import aliased

# 定义基类
Base = declarative_base()


# 定义数据模型
class DeviceDataModel(Base):
    __tablename__ = 'ads_veh_st_collect_data_protocol_21_list'
    id = Column(Integer, primary_key=True)

    device_id = Column(Integer)

    device_time = Column(String(50))

    vehicle_speed = Column(Numeric(10, 2))

    speed_limit = Column(Numeric(10, 2))

    slope_linear = Column(Numeric(10, 4))

    curvature = Column(Numeric(10, 6))

    lane_curvature = Column(Numeric(10, 6))

    ins_fuelcon = Column(Numeric(10, 6))

    eng_speed = Column(Numeric(10, 2))

    acc_pedal_press_level = Column(Numeric(10, 6))

    brk_pedal_press_level = Column(Numeric(10, 6))

    eng_torque = Column(Numeric(10, 2))

    steering_wheel_angle = Column(Numeric(10, 2))

    gear_box_gear_position = Column(String(20))

    lane_heading = Column(Numeric(10, 6))

    longi = Column(Numeric(12, 8))

    lati = Column(Numeric(12, 8))

    gps_speed = Column(Numeric(10, 4))

    altitude = Column(Numeric(10, 4))

    truck_speed_limits = Column(Numeric(10, 2))

    number_of_lanes = Column(Integer)

    tunnel = Column(Integer)

    bridge = Column(Integer)

    target_distance = Column(Numeric(10, 2))

    address = Column(String(20))

    weather = Column(Text())

    calc_slope = Column(Numeric(10, 4))

    driver_timer = Column(Integer)

    break_timer_single = Column(Integer)

    create_time = Column(DateTime)

    update_time = Column(DateTime)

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


class DeviceDatabaseManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_device_datas(self, limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(DeviceDataModel)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def device_data_count(self, DeviceDataModel, filters=None):
        """
        返回满足条件的数据条数
        """
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(DeviceDataModel)

            # 应用过滤条件
            for field, value in filters.items():
                col = getattr(DeviceDataModel, field, None)
                if not col:
                    continue
                if isinstance(value, (list, tuple, set)):
                    query = query.filter(col.in_(value))
                else:
                    query = query.filter(col == value)

            count = query.count()  # 直接返回整数
            return count

        finally:
            session.close()

    def device_datas_query(self, DeviceDataModel, filters: dict = None, limit: int = 10, offset: int = 0):
        """
        通用查询方法，根据 filters 动态构建 SQLAlchemy 查询
        :param DeviceDataModel: ORM 模型
        :param filters: 字典形式的过滤条件，如 {"device_id": "1001", "status": "active"}
        :param limit: 查询条数
        :param offset: 偏移量
        :return: 查询结果列表
        """
        filters = filters or {}

        session = self.Session()
        try:
            query = session.query(DeviceDataModel)

            # 动态添加过滤条件
            for field, value in filters.items():
                if value is None:
                    continue

                # 处理特殊范围查询字段
                if field == 'start_longi':
                    query = query.filter(DeviceDataModel.longi >= value)
                elif field == 'end_longi':
                    query = query.filter(DeviceDataModel.longi <= value)
                elif field == 'start_lat':
                    query = query.filter(DeviceDataModel.lati >= value)
                elif field == 'end_lat':
                    query = query.filter(DeviceDataModel.lati <= value)
                elif field == 'device_date':
                    # 日期匹配
                    query = query.filter(
                        func.from_unixtime(DeviceDataModel.device_time / 1000).cast(Date) == value
                    )
                else:
                    # 其他字段的精确匹配
                    col = getattr(DeviceDataModel, field, None)
                    if col is not None:
                        query = query.filter(col == value)
            query = query.order_by(DeviceDataModel.device_time)
            # 打印生成的 SQL 查询语句，调试用
            print("Generated SQL:")
            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

    def device_data_and_info_query(self, DeviceDataModel, DeviceInfoModel, filters=None,
                                   fields=None, limit=10, offset=0):
        filters = filters or {}
        fields = fields or []

        session = self.Session()
        try:
            query = session.query()

            # Fields
            for field in fields:
                col = getattr(DeviceDataModel, field, None) or getattr(PCCDataModel, field, None)
                # or getattr(DeviceInfoModel, field, None) \

                if col:
                    query = query.add_column(col)

            # # JOIN 设备基本信息
            # query = query.join(
            #     DeviceInfoModel,
            #     collate(DeviceDataModel.device_id, 'utf8mb4_0900_ai_ci')
            #     == DeviceInfoModel.device_id
            # )

            # OUTER JOIN PCC 数据

            query = query.outerjoin(
                PCCDataModel,
                and_(
                    collate(DeviceDataModel.device_id, 'utf8mb4_0900_ai_ci') == PCCDataModel.device_id,
                    DeviceDataModel.device_time == PCCDataModel.device_time
                )
            )

            # Apply filters
            for field, value in filters.items():
                col = getattr(DeviceDataModel, field, None) or getattr(PCCDataModel, field, None)
                # or getattr(DeviceInfoModel, field, None) \

                if not col:
                    print(f"Warning: Field '{field}' not found.")
                    continue

                if field == "longi":
                    query = query.filter(DeviceDataModel.longi.between(value[0], value[1]))
                elif field == "lati":
                    query = query.filter(DeviceDataModel.lati.between(value[0], value[1]))
                elif field == "device_date":
                    query = query.filter(
                        func.from_unixtime(DeviceDataModel.device_time / 1000).cast(Date) == value
                    )
                else:
                    if isinstance(value, (list, tuple, set)):
                        query = query.filter(col.in_(value))
                    else:
                        query = query.filter(col == value)

            # Pagination
            query = query.offset(offset).limit(limit)

            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            return query.all()
        finally:
            session.close()

    def device_data_group_by_day_detail(self, DeviceDataModel, filters=None):
        filters = filters or {}
        session = self.Session()
        try:
            # 计算日期列
            date_col = func.from_unixtime(DeviceDataModel.device_time / 1000).cast(Date)

            # --- Step 1: 构建 query ---
            query = session.query(DeviceDataModel)

            # 过滤条件
            for field, value in filters.items():
                col = getattr(DeviceDataModel, field, None)
                if not col:
                    continue
                if isinstance(value, (list, tuple, set)):
                    query = query.filter(col.in_(value))
                else:
                    query = query.filter(col == value)

            # 分组
            query = query.group_by(
                DeviceDataModel.device_id,
                date_col
            )

            # --- Step 2: 排序、执行 ---
            query = query.order_by(
                DeviceDataModel.device_id,
                date_col
            )

            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            return query.all()

        finally:
            session.close()

    def get_device_datas_with_interval(self, DeviceDataModel, filters=None, limit=10, offset=0):
        """获取时间间隔只有1秒的设备数据"""
        session = self.Session()
        try:
            # 获取DeviceDataModel的别名
            aliased_device = aliased(DeviceDataModel)

            # 查询DeviceDataModel和它的别名，使用LAG来获取前一条记录的device_time
            query = session.query(
                DeviceDataModel,
                aliased_device.device_time.label('prev_device_time')
            ).join(
                aliased_device, DeviceDataModel.device_id == aliased_device.device_id
            ).filter(
                # 计算两条记录的时间差，筛选出时间差为1秒的数据
                func.abs(DeviceDataModel.device_time - aliased_device.device_time) == 1000
            )

            # 处理过滤条件
            if filters:
                for field, value in filters.items():
                    col = getattr(DeviceDataModel, field, None)
                    if col is None:
                        continue
                    if isinstance(value, (list, tuple, set)):  # 处理范围查询
                        query = query.filter(col.in_(value))
                    else:
                        query = query.filter(col == value)

            # 应用偏移量和限制
            query = query.offset(offset).limit(limit)

            # 打印生成的 SQL 查询语句
            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            # 执行查询
            result = query.all()
            # 返回 SQLAlchemy Model 对象，不是字典
            return [record[0] for record in result]  # 只取 DeviceDataModel 实例，不再转换为字典


        finally:
            session.close()

    def get_device_datas_with_interval_count(self,DeviceDataModel, filters=None):
        """获取时间间隔只有1秒的设备数据"""
        session = self.Session()
        try:
            # 获取DeviceDataModel的别名
            aliased_device = aliased(DeviceDataModel)

            # 查询DeviceDataModel和它的别名，使用LAG来获取前一条记录的device_time
            query = session.query(
                DeviceDataModel,
                aliased_device.device_time.label('prev_device_time')
            ).join( aliased_device, DeviceDataModel.device_id == aliased_device.device_id
            ).filter(
                # 计算两条记录的时间差，筛选出时间差为1秒的数据
                func.abs(DeviceDataModel.device_time - aliased_device.device_time) == 1000
            )
            # 过滤条件
            for field, value in filters.items():
                col = getattr(DeviceDataModel, field, None)
                if not col:
                    continue
                if isinstance(value, (list, tuple, set)):
                    query = query.filter(col.in_(value))
                else:
                    query = query.filter(col == value)
            count = query.count()  # 直接返回整数
            return count
        finally:
            session.close()


