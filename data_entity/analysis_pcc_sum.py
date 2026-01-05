import json

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Numeric, DateTime, Text, literal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, aliased
from sqlalchemy.dialects import mysql
from sqlalchemy.dialects.mysql import LONGTEXT
from data_entity.segment_tag import SegmentTagModel

# 定义基类
Base = declarative_base()


# 定义数据模型
class AnalysisPCCSUMModel(Base):
    __tablename__ = 'dwd_analysis_data_pcc'
    id = Column(Integer, primary_key=True)
    road_id = Column(Integer)
    device_id = Column(Integer)
    time_start = Column(Integer)

    time_end = Column(Integer)

    origin = Column(String(255))

    destination = Column(String(255))

    tag_id = Column(Integer)

    tag_value = Column(String(255))
    slopes = Column(Text)
    max_longi = Column(Numeric(10, 6))

    min_longi = Column(Numeric(10, 6))

    max_lati = Column(Numeric(10, 6))

    min_lati = Column(Numeric(10, 6))

    points = Column(LONGTEXT)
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


class AnalysisPCCSUMManager:
    def __init__(self, connection_string):
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_Analysis_data(self, AnalysisPCCSUMModel, filters: dict = None, limit: int = None):
        """获取列表"""
        session = self.Session()
        try:
            # 给 SegmentTagModel 起个别名（可选）
            tag_alias = aliased(SegmentTagModel)

            # 查询 AnalysisDataModel，同时获取 tag name
            query = session.query(
                AnalysisPCCSUMModel,
                tag_alias.bist_tag.label("tag_name")  # 或者 tag_alias.name，如果字段是 name
            ).join(
                tag_alias, AnalysisPCCSUMModel.tag_id == tag_alias.id
            )
            # 过滤条件
            for field, value in filters.items():
                col = getattr(AnalysisPCCSUMModel, field, None)
                if not col:
                    continue
                if isinstance(value, (list, tuple, set)):
                    query = query.filter(col.in_(value))
                else:
                    query = query.filter(col == value)
            print("Generated SQL:")
            print(str(query.statement.compile(dialect=mysql.dialect())))
            if limit is not None:
                query = query.limit(limit)

            results = query.all()
            # 将结果转换成字典列表
            analysis_data = [
                {**obj.to_dict(), "tag_name": tag_name}
                for obj, tag_name in results
            ]
            return analysis_data
        finally:
            session.close()

    def insert_data(self, analysis_data_entity):
        """
        插入一条新的分析数据
        :param analysis_data_entity: 传入一个 AnalysisDataModel 实例
        :return: 新插入数据的 ID
        """
        session = self.Session()
        try:
            # 将实体类实例添加到 session
            session.add(analysis_data_entity)

            # 提交事务
            session.commit()

            # 返回新插入数据的 ID
            return analysis_data_entity.id
        except Exception as e:
            session.rollback()  # 发生错误时回滚
            print(f"Error inserting data: {e}")
            return None
        finally:
            session.close()
