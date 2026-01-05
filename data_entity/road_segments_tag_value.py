import json
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 定义基类
Base = declarative_base()

class RoadSegmentTagValueModel(Base):
    __tablename__ = 'road_segments_tag_value'
    id = Column(Integer, primary_key=True)
    seg_tag_id = Column(Integer, nullable=True, comment='路段的标签id或者属性id')
    seg_tag_name = Column(String(255), nullable=True, comment='标签的名字')
    seg_tag_value = Column(String(255), nullable=True, comment='标签的值')
    seg_tag_type = Column(String(255), nullable=True, comment='0：标签，1：属性')
    seg_tag_parent = Column(String(255), nullable=True, comment='属性父级id')

    def to_dict(self):
        """将对象转换为字典"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if hasattr(value, 'isoformat'):  # 处理 datetime
                value = value.isoformat()
            elif hasattr(value, 'quantize'):  # 处理 Decimal
                value = float(value)
            result[column.name] = value
        return result

    def to_json(self):
        """将对象转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


class RoadSegmentTagValueManager:
    def __init__(self, connection_string):
        # 创建数据库连接和会话
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_road_segment_tag_value(self, limit: int = None):
        """获取列表"""
        session = self.Session()
        try:
            query = session.query(RoadSegmentTagValueModel)
            if limit is not None:
                query = query.limit(limit)

            return query.all()
        finally:
            session.close()

    def insert_road_segment_tag_value(self, data_dict):
        """插入一条新的 road_segments_tag_value 数据"""
        session = self.Session()
        try:
            # 创建 RoadSegmentTagValueModel 实例
            road_segment_tag_value = RoadSegmentTagValueModel(**data_dict)

            # 将实例添加到 session
            session.add(road_segment_tag_value)

            # 提交事务
            session.commit()

            # 返回新插入数据的 ID
            return road_segment_tag_value.id
        except Exception as e:
            session.rollback()  # 发生错误时回滚
            print(f"Error inserting data: {e}")
            return None
        finally:
            session.close()

    def road_segment_tag_value_query(self,RoadSegmentTagValueModel, filters: dict = None, limit: int = 100, off: int = 0):
        """
        根据 filters 动态构建 SQLAlchemy 查询
        :param filters: 字典形式的过滤条件，如 {"seg_tag_id": 3, "seg_tag_type": "标签"}
        :param limit: 查询条数
        :param off: 偏移量
        :return: 查询结果列表
        """
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(RoadSegmentTagValueModel)
            # 动态添加过滤条件
            for field, value in filters.items():
                col = getattr(RoadSegmentTagValueModel, field, None)
                if col is not None and value is not None:
                    query = query.filter(col == value)

            query = query.offset(off).limit(limit)
            return query.all()
        finally:
            session.close()

