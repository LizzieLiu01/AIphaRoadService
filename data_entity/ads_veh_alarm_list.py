import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey,Numeric, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# 定义基类
Base = declarative_base()

# 定义数据模型
class AdsVehAlarmModel(Base):
    __tablename__ = 'ads_veh_alarm_list'
    id =  Column(Integer, primary_key=True)
    device_id = Column(Integer)
    device_time = Column(String(50))
    tick = Column(String(100))
    algo_exception_state = Column(Integer)
    alarm_code=Column(String(50))
    one_level_name=Column(String(100))
    alarm_name=Column(String(200))
    alarm_set_ident=Column(String(100))
    alarm_code_desc=Column(String(500))
    alarm_code_desc_cn=Column(String(500))
    brake_level=Column(Integer) 
    brake_pressure=Column( Numeric(10, 2))
    actul_pressure=Column( Numeric(10, 2))
    alarm_level=Column(Integer)
    alarm_isdelete = Column(Integer)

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
#
# def to_dict(self):
#     return {c.name: getattr(self, c.name) for c in self.__table__.columns}
#
#
# def to_json(self):
#     return json.dumps(self.to_dict(), default=str)

# 数据库操作类
class DatabaseManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def create_tables(self):
        """创建所有表"""
        Base.metadata.create_all(self.engine)
        print("表创建成功")

    def add_alarm(self, name, code, device_id, device_time):
        """添加"""
        session = self.Session()
        try:
            ads_alarm = AdsVehAlarmModel(
                alarm_name=name,
                alarm_code=code,
                device_id=device_id,
                device_time=device_time
            )
            session.add(ads_alarm)
            session.commit()
            print(f" 名称 '{name}' 添加成功，ID: {ads_alarm.id}")
            return ads_alarm
        except Exception as e:
            session.rollback()
            print(f"添加失败: {e}")
        finally:
            session.close()

    def get_alarms(self, active_only=0,limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(AdsVehAlarmModel)
            if active_only:
                query = query.filter(AdsVehAlarmModel.alarm_isdelete == active_only)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def update_alarm(self, id, new_stock):
        """更新"""
        session = self.Session()
        try:
            alarm = session.query(AdsVehAlarmModel).filter(AdsVehAlarmModel.id == id).first()
            if alarm:
                alarm.stock = new_stock
                session.commit()
                print(f" {alarm.name} 库存更新为 {new_stock}")
                return True
            return False
        except Exception as e:
            session.rollback()
            print(f"更新库存失败: {e}")
            return False
        finally:
            session.close()