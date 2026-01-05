import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
# 定义基类
Base = declarative_base()


# 定义数据模型
class DeviceInfoModel(Base):
    __tablename__ ='dim_st_device_p_1d'
    id = Column(Integer, primary_key=True)

    device_id = Column(String)
    sim_card_identity =Column(String(255))
    
   #'sim卡号',
    device_protocol = Column(Integer)
    
   #'协议类型',
    vehicle_id = Column(Integer)
    
   #'绑定车辆id（0未绑定）',
    device_operate_state = Column(Integer)
    
   #'设备运行状态,1：正常,2:脱网,3:暂停,4：已拆除',
    note =Column(String(255))
    
   #'备注1',
    remarks =Column(String(255))
    
   #'备注2',
    ext_device_number =Column(String(255))
   
    product_name =Column(String(255))
    
   #'产品类型',
    controller_version =Column(String(255))
    
   #'控制器当前版本',
    controller_state = Column(Integer)
    
   #'0待升级,1升级中,2已升级至当前版本,3下载软件包失败,4下载软件包完成',
    collector_version =Column(String(255))
    
   #'采集器当前版本',
    collector_state = Column(Integer)
    
   #'0待升级,1升级中,2已升级至当前版本,3下载软件包失败,4下载软件包完成',
    last_bind_time = Column(Integer)
    
   #'最后一次绑定时间',
    perceptual_soft_version =Column(String(255))
    
   #'感知算法库版本号',
    brake_soft_version =Column(String(255))
    
   #'制动算法库版本',
    controller_running_version =Column(String(255))
    
   #'当前运行控制器版本',
    dcs_running_version =Column(String(255))
   
    camera_command = Column(Integer)
   
    insert_time = Column(Integer)
    
   #'创建时间',
    update_time = Column(Integer)
    
   #'修改时间',
    is_delete = Column(Integer)
    
   #'是否删除：0未删除，1已删除',
    delete_time = Column(Integer)
    
   #'删除时间',
    auto_update_time=Column(String(100))
   
    default_ctrl_version =Column(String(255))
    
   #'初始控制器版本',
    default_collect_version =Column(String(255))
    
   #'发动机转速',
    default_vsc_version =Column(String(255))
    
   #'初始vsc版本',
    vsc_version =Column(String(255))
    
   #'下发的vsc版本',
    vsc_version_state = Column(Integer)
    
   #'vsc版本下发状态',
    running_vsc_version =Column(String(255))
    
   #'当前vsc版本',
    set_parameters=Column(Text())
   #'各项配置参数',
    running_parameters=Column(Text())
   #'运行中参数',
    set_collect_state = Column(Integer)
    
   #'采集器下发状态',
    set_ctrl_state = Column(Integer)
    
   #'控制器下发状态',
    set_vsc_version_state = Column(Integer)
    
   #'vsc下发状态',
    set_eaeb_version_state = Column(Integer)
   
    set_bsd_version_state = Column(Integer)
   
    set_apk_version_state = Column(Integer)
   
    input_project_id = Column(Integer)
   
    bsd_version =Column(String(255))
   
    bsd_version_state = Column(Integer)
   
    apk_version =Column(String(255))
   
    apk_version_state = Column(Integer)
   
    eaeb_version =Column(String(255))
   
    eaeb_version_state = Column(Integer)
   
    running_apk_version=Column(Text()),
    running_bsd_version=Column(Text()),
    running_eaeb_version=Column(Text()),
    ext_sim_number =Column(String(255))

    # '分区字段（Hive Partition）'
    ds =Column(String(20))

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


class DeviceInfoModelManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_vehicle_info_data(self, limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(DeviceInfoModel)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def device_info_query(self, DeviceInfoModel, filters: dict = None, limit: int = 10, offset: int = 0):
        filters = filters or {}

        session = self.Session()
        try:
            query = session.query(DeviceInfoModel)
            for field, value in filters.items():
                col = getattr(DeviceInfoModel, field, None)
                if col is not None:
                    query = query.filter(col == value)  # 过滤条件
            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()



