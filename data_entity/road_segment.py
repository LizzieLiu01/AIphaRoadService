import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects import mysql
from datetime import datetime

# 定义基类
Base = declarative_base()


# 定义数据模型
class RoadSegmentModel(Base):
    __tablename__ = 'base_info_road_segment'
    id = Column(Integer, primary_key=True)
    bir_id = Column(Integer)
    birs_tag_ids = Column(Integer)
    min_longi = Column(Numeric(10, 8))
    max_longi = Column(Numeric(10, 8))
    max_lati = Column(Numeric(10, 8))
    min_lati = Column(Numeric(10, 8))
    birs_all_origins = Column(Text())
    birs_all_destinations = Column(Text())
    birs_all_paths = Column(Text())
    birs_device_ids = Column(Text())
    intersection_type= Column(String(100))
    birs_create_time = Column(DateTime)
    birs_update_time = Column(DateTime)
    birs_creator = Column(String(200))
    birs_updator = Column(String(200))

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


class RoadSegmentManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_vehicle_info_data(self, limit=10):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(RoadSegmentModel)
            query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def segment_info_query(self, RoadSegmentModel, filters: dict = None, limit: int = 10, offset: int = 0):
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(RoadSegmentModel)
            for field, value in filters.items():
                col = getattr(RoadSegmentModel, field, None)
                if col is not None:
                    query = query.filter(col == value)  # 过滤条件
            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

    from datetime import datetime

    def insert_segment_tag(self, **kwargs):
        """动态插入新的数据记录"""
        session = self.Session()
        try:
            # 获取当前时间
            current_time = datetime.utcnow()
            # 设置默认值：如果没有传入必需字段，则使用默认值
            defaults = {
                'birs_update_time': current_time,  # 当前时间
                'birs_creator': kwargs.get('bist_updator', None),  # 如果没有创建者，默认为更新者
                'birs_updator': kwargs.get('bist_creator', None),  # 默认为创建者
            }
            # 更新 kwargs，确保所有字段都有值
            for field, default_value in defaults.items():
                if field not in kwargs:
                    kwargs[field] = default_value
            # 动态创建对象
            new_segment_tag = RoadSegmentModel(**kwargs)  # 使用传入的关键字参数创建模型实例
            session.add(new_segment_tag)  # 添加到会话
            session.commit()  # 提交事务
            return new_segment_tag  # 返回新插入的对象
        except Exception as e:
            session.rollback()  # 如果出错，回滚事务
            print(f"Error inserting data: {e}")
        finally:
            session.close()

    def update_segment_tag(self, segment_tag_id, **kwargs):
        """根据 ID 动态更新数据"""
        session = self.Session()
        try:
            # 查找要更新的记录
            segment_tag = session.query(RoadSegmentModel).filter(RoadSegmentModel.id == segment_tag_id).first()
            if not segment_tag:
                print(f"SegmentTag with ID {segment_tag_id} not found.")
                return None

            # 更新传入的字段
            for key, value in kwargs.items():
                # 确保字段存在于模型中
                if hasattr(segment_tag, key):
                    setattr(segment_tag, key, value)

            # 更新时间字段
            segment_tag.bist_update_time = datetime.utcnow()  # 更新修改时间

            session.commit()  # 提交事务
            return segment_tag  # 返回更新后的对象
        except Exception as e:
            session.rollback()  # 如果出错，回滚事务
            print(f"Error updating data: {e}")
        finally:
            session.close()
