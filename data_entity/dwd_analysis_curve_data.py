import json
from datetime import datetime
from sqlalchemy import (
    Column, BigInteger, Integer, String, Text,
    DateTime, Double, TIMESTAMP
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from sqlalchemy import create_engine,or_
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects import mysql

Base = declarative_base()


class AnalysisCurveDataModel(Base):
    __tablename__ = 'dwd_analysis_curve_data'

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment='主键')

    device_id = Column(String(32), nullable=False, comment='设备ID')
    road_id = Column(Integer, nullable=False, comment='路ID')
    start_time = Column(BigInteger, nullable=False, comment='段起始时间(ms)')
    end_time = Column(BigInteger, nullable=False, comment='段结束时间(ms)')

    origin = Column(String(64), nullable=False, comment='起点经纬度 lon,lat')
    destination = Column(String(64), nullable=False, comment='终点经纬度 lon,lat')

    points = Column(Text, nullable=False, comment='轨迹点 polyline')
    headings = Column(Text, nullable=False, comment='heading 序列')
    heading_diffs = Column(Text, nullable=False, comment='heading 差值序列')

    signed_turn = Column(Double, nullable=False, comment='累计带符号转角(度)')
    diff_sign = Column(Integer, nullable=False, comment='方向: -1左,0直,1右')

    # point_count = Column(Integer, comment='点数')

    create_time = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        comment='创建时间'
    )

    # ---------- 通用方法 ----------
    def to_dict(self):
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.isoformat()
            result[column.name] = value
        return result

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False)


class AnalysisCurveDataManager:

    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    # ---------- 查询 ----------
    def list_segments(self, filters: dict = None, limit: int = None, is_equal=True):
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(AnalysisCurveDataModel)
            for field, value in filters.items():
                col = getattr(AnalysisCurveDataModel, field, None)
                if col is not None:
                    if isinstance(value, (list, tuple, set)):  # 处理范围查询
                        query = query.filter(col.in_(value))
                    else:
                        if is_equal:
                            query = query.filter(col == value)
                        else:
                            query = query.filter(col.like(f"%{value}%"))

            query = query.filter(
                or_(
                    AnalysisCurveDataModel.signed_turn >= 30,
                    AnalysisCurveDataModel.signed_turn <= -30
                )
            )
            print("Generated SQL:")
            print(query.statement.compile(dialect=mysql.dialect()))
            if limit is not None:
                query = query.limit(limit)

            results = query.all()
            return results
        finally:
            session.close()
    def all_segments(self, filters: dict = None, limit: int = None, is_equal=True, signed_turn : int = None):
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(AnalysisCurveDataModel)
            for field, value in filters.items():
                col = getattr(AnalysisCurveDataModel, field, None)
                if col is not None:
                    if isinstance(value, (list, tuple, set)):  # 处理范围查询
                        query = query.filter(col.in_(value))
                    else:
                        if is_equal:
                            query = query.filter(col == value)
                        else:
                            query = query.filter(col.like(f"%{value}%"))


            print("Generated SQL:")
            print(query.statement.compile(dialect=mysql.dialect()))
            if signed_turn is not None:
                query = query.filter(
                    or_(
                        AnalysisCurveDataModel.signed_turn >= signed_turn,
                        AnalysisCurveDataModel.signed_turn <= -signed_turn
                    )
                )
            if limit is not None:
                query = query.limit(limit)

            results = query.all()
            return results
        finally:
            session.close()
    # ---------- 插入 ----------
    def insert_segment(self, **kwargs):
        session = self.Session()
        try:
            segment = AnalysisCurveDataModel(**kwargs)
            session.add(segment)
            session.commit()
            return segment
        except Exception as e:
            session.rollback()
            print(f"Insert error: {e}")
            raise
        finally:
            session.close()

    # ---------- 更新 ----------
    def update_segment(self, segment_id, **kwargs):
        session = self.Session()
        try:
            segment = session.query(AnalysisCurveDataModel) \
                .filter(AnalysisCurveDataModel.id == segment_id).first()

            if not segment:
                return None

            for key, value in kwargs.items():
                if hasattr(segment, key):
                    setattr(segment, key, value)

            session.commit()
            return segment
        except Exception as e:
            session.rollback()
            print(f"Update error: {e}")
            raise
        finally:
            session.close()
