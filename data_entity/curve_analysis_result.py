from sqlalchemy import (
    create_engine, Column, Integer, BigInteger, String,
    Numeric, DateTime, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

Base = declarative_base()


class CurveAnalysisResultModel(Base):
    __tablename__ = "curve_analysis_result"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    device_id = Column(BigInteger, nullable=False)

    curve_index = Column(Integer, nullable=False)
    point_count = Column(Integer, nullable=False)

    start_point = Column(String(100), nullable=False)
    end_point = Column(String(100), nullable=False)

    avg_radius_m = Column(Numeric(10, 4), nullable=False)
    min_radius_m = Column(Numeric(10, 4), nullable=False)
    max_turn_rate_deg_per_m = Column(Numeric(10, 6), nullable=False)

    curve_type = Column(String(50))
    points = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        """模型转字典"""
        result = {}
        for c in self.__table__.columns:
            v = getattr(self, c.name)
            if hasattr(v, 'isoformat'):
                v = v.isoformat()
            elif hasattr(v, 'quantize'):  # Decimal
                v = float(v)
            result[c.name] = v
        return result

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False)
class CurveAnalysisResultManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    # -----------------------
    # 查询列表
    # -----------------------
    def query(self, filters: dict = None, limit: int = 10, offset: int = 0):
        session = self.Session()
        filters = filters or {}
        try:
            query = session.query(CurveAnalysisResultModel)
            for field, value in filters.items():
                col = getattr(CurveAnalysisResultModel, field, None)
                if col is not None:
                    query = query.filter(col == value)

            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()

    # -----------------------
    # 新增
    # -----------------------
    def insert(self, **kwargs):
        session = self.Session()
        try:
            # 设置自动生成字段（如果用户没提供）
            if 'created_at' not in kwargs:
                kwargs['created_at'] = datetime.utcnow()

            obj = CurveAnalysisResultModel(**kwargs)
            session.add(obj)
            session.commit()
            return obj
        except Exception as e:
            session.rollback()
            print(f"[INSERT ERROR] {e}")
            return None
        finally:
            session.close()

    # -----------------------
    # 更新
    # -----------------------
    def update(self, record_id, **kwargs):
        session = self.Session()
        try:
            obj = session.query(CurveAnalysisResultModel).filter(
                CurveAnalysisResultModel.id == record_id
            ).first()

            if not obj:
                print(f"Record id {record_id} not found.")
                return None

            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)

            session.commit()
            return obj
        except Exception as e:
            session.rollback()
            print(f"[UPDATE ERROR] {e}")
            return None
        finally:
            session.close()

    # -----------------------
    # 删除
    # -----------------------
    def delete(self, record_id):
        session = self.Session()
        try:
            obj = session.query(CurveAnalysisResultModel).filter(
                CurveAnalysisResultModel.id == record_id
            ).first()

            if not obj:
                print(f"Record id {record_id} not found.")
                return False

            session.delete(obj)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            print(f"[DELETE ERROR] {e}")
            return False
        finally:
            session.close()
