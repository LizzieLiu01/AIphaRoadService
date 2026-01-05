from sqlalchemy import Column, Integer, String, Numeric,Text
from sqlalchemy.ext.declarative import declarative_base
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects import mysql

Base = declarative_base()


class RoadSegmentClusterLogModel(Base):
    __tablename__ = 'road_segment_cluster_log'

    id = Column(Integer, primary_key=True, autoincrement=True)
    cluster_seq = Column(String(100))  # 聚合序号
    road_id = Column(Integer)  # 路名ID
    tag_id = Column(Integer)  # 标签id
    tag_value = Column(String(100))  # 标签值
    avg_slope = Column(Integer)  #
    max_slope = Column(Integer)  #
    min_slope = Column(Integer)  #
    cluster_count = Column(Integer)  # 聚类点数
    langi = Column(Numeric(12, 8))  # 经度
    lati = Column(Numeric(12, 8))  # 纬度
    near_analysis_id = Column(Integer, nullable=True, comment='最近点的分析数据id,用于查找中间点')
    points = Column(Text())  #聚合的点
    cluster_type = Column(Integer)  # 0:起点，1:终点

    def to_dict(self):
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            # 处理 Decimal
            if hasattr(value, "quantize"):
                value = float(value)
            result[column.name] = value
        return result

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False)


class RoadSegmentClusterLogManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def query(self, filters=None, limit: int = None, offset=0):
        session = self.Session()
        filters = filters or {}
        try:
            query = session.query(RoadSegmentClusterLogModel)
            for field, value in filters.items():
                col = getattr(RoadSegmentClusterLogModel, field, None)
                if col is not None:
                    query = query.filter(col == value)

            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            if limit is not None:
                 query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

    def insert(self, **kwargs):
        session = self.Session()
        try:
            new_rec = RoadSegmentClusterLogModel(**kwargs)
            session.add(new_rec)
            session.commit()
            return new_rec
        except Exception as e:
            session.rollback()
            print("Insert Error:", e)
            return None
        finally:
            session.close()

    def update(self, record_id, **kwargs):
        session = self.Session()
        try:
            obj = session.query(RoadSegmentClusterLogModel).filter(
                RoadSegmentClusterLogModel.id == record_id
            ).first()

            if not obj:
                print(f"Record {record_id} not found")
                return None

            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)

            session.commit()
            return obj
        except Exception as e:
            session.rollback()
            print("Update Error:", e)
            return None
        finally:
            session.close()
