import json


from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
from   data_entity.device_info  import  DeviceInfoModel
from   data_entity.device_data import  DeviceDataModel
# 定义基类
Base = declarative_base()

# 定义数据模型
class VehicleDataModel(Base):
    __tablename__ = 'dim_st_vehicle_p_1d'
    id = Column(Integer, primary_key=True)
    vehicle_id = Column(String(50))
    #'车牌号',
    engine_number = Column(String(100))
    #'发动机号',
    vehicle_identi_code = Column(String(100))
    #'车架号（车辆识别码）',
    org_id = Column(Integer)
    #'车辆所属组织',
    company_id = Column(Integer)
    #'公司id',
    vehicle_industry_type= Column(Integer)
    #'车辆行业类型（0:未知1:出租运输2:国际道路运输3:机动车驾驶员培训4:道路危险货物运输5:道路旅客运输6:汽车租赁7:站场服务8:机动车维修9:道路货物运输10:物流11:渣土12:危化品13:客运）',
    vehicle_type_id = Column(Integer)
    #'车辆品牌型号',
    insert_time = Column(Integer)
    #'创建时间',
    update_time = Column(Integer)
    #'修改时间',
    is_delete= Column(Integer)

    #'是否删除数据，0未删除，1已删除，默认0',
    delete_time = Column(Integer)
    #'最后删除时间',
    device_bind_state= Column(Integer)
    #'1未绑定2已绑定',
    is_change_bind= Column(Integer)

    #'是否换绑过设备，0没绑定过，1第一次绑定，2换绑过，默认0',
    first_bind_time = Column(Integer)
    #'第一次绑定时间',
    driver_name = Column(String(100))
    #'司机姓名',
    driver_mobile=Column(String(20))
    #'司机电话',
    product_name = Column(String(100))
    #'产品类型',
    installation_type= Column(Integer)
    #'1：正式订单  2：试装',
    auto_update_time= Column(DateTime)
    #'自动更新时间字段',
    remark=Column(String(100))
    #'备注',
    define_number = Column(String(100))
    #'自定义编号',
    is_tmp= Column(Integer)
    #'是否是临牌  1：是 ，0：否',
    activate_time = Column(Integer)
    #'激活日期',
    data_from= Column(Integer)
    #'数据来源 1 后台 2 crm',
    cooperation_id = Column(Integer)
    #'业务模式',
    insured_name = Column(String(100))
    #'投保人',
    remove_device_check_time = Column(Integer)
    #'拆除时间',
    last_bind_check_time = Column(Integer)
    #'最后一次复审通过时间(安装时间)',
    order_time = Column(Integer)
    #'客户下单日期',
    crm_vehicle_id = Column(String(100))
    #'车辆主数据id',
    ds=Column(String(10))
    #'分区字段',
    create_time = Column(DateTime)
    modify_time = Column(DateTime)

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


class VehicleModelManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)




    def vehicle_data_query(self, VehicleDataModel, filters: dict = None, limit: int = 10, offset: int = 0):
        filters = filters or {}

        session = self.Session()
        try:
            query = session.query(VehicleDataModel)
            # 动态添加过滤条件
            for field, value in filters.items():
                col = getattr(VehicleDataModel, field, None)
                if value is None:
                  if isinstance(value, (list, tuple, set)):
                    query = query.filter(col.in_(value))
                  else:
                    query = query.filter(col == value)  # 其他字段的等于过滤条件
            # 打印生成的 SQL 查询语句，调试用
            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

    def query_vehicle_with_type(self, VehicleDataModel, VehicleTypeModel,
                                filters: dict = None,
                                fields: list = None,
                                limit: int = 50,
                                offset: int = 0):

        filters = filters or {}
        session = self.Session()
        try:
            from sqlalchemy import collate

            # ---- 1. 基础查询：先 select_from，不能提前 distinct 或 columns ----
            query = session.query().select_from(VehicleDataModel)

            # ---- 2. JOIN 所有表 ----
            query = (
                query.join(
                    VehicleTypeModel,
                    VehicleDataModel.vehicle_type_id == VehicleTypeModel.vehicle_type_id,
                )
                .join(
                    DeviceInfoModel,
                    VehicleDataModel.id == DeviceInfoModel.vehicle_id,
                )
                .join(
                    DeviceDataModel,
                    collate(DeviceInfoModel.device_id, "utf8mb4_0900_ai_ci")
                    == collate(DeviceDataModel.device_id, "utf8mb4_0900_ai_ci"),
                )
            )

            # ---- 3. 选择字段 ----
            if fields:
                cols = []
                for f in fields:
                    for model in (VehicleDataModel, VehicleTypeModel, DeviceInfoModel, DeviceDataModel):
                        if hasattr(model, f):
                            cols.append(getattr(model, f))
                            break
                    else:
                        raise Exception(f"Unknown field: {f}")

                query = query.with_entities(*cols)
            else:
                # 默认选择所有 VehicleDataModel 字段
                query = query.with_entities(VehicleDataModel)

            # ---- 4. DISTINCT 放在 JOIN 和 with_entities 之后 ----
            query = query.distinct()

            # ---- 5. 动态过滤 ----
            for field, value in filters.items():
                if value is None:
                    continue

                col = None
                for model in (VehicleDataModel, VehicleTypeModel, DeviceInfoModel, DeviceDataModel):
                    if hasattr(model, field):
                        col = getattr(model, field)
                        break

                if col is None:
                    continue

                if isinstance(value, list):
                    query = query.filter(col.in_(value))
                else:
                    query = query.filter(col == value)

            # ---- 6. 排序 ----
            query = query.order_by(VehicleDataModel.vehicle_id.desc())

            # ---- 7. 打印 SQL ----
            print("Generated SQL:")
            print(str(query.statement.compile(compile_kwargs={"literal_binds": True})))

            # ---- 8. 分页 ----
            query = query.offset(offset).limit(limit)

            return query.all()

        finally:
            session.close()




