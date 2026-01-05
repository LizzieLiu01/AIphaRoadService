import json
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Define the base class for the models
Base = declarative_base()


# Define the RoadSegment model
class RoadSegmentInfoModel(Base):
    __tablename__ = 'base_info_road_segment_info'

    id = Column(Integer, primary_key=True, autoincrement=True)
    bir_id = Column(Integer, nullable=True, comment='道路id')
    birs_tag_id = Column(String(255), nullable=True, comment='路段的标签id')
    birs_origin = Column(Text, nullable=True, comment='路段开始经纬度')
    birs_destination = Column(Text, nullable=True, comment='路段结束经纬度')
    birs_points = Column(LONGTEXT, nullable=True, comment='中间路段轨迹点')
    birs_create_time = Column(DateTime, nullable=True, comment='创建时间')
    birs_update_time = Column(DateTime, nullable=True, comment='更新时间')
    near_analysis_id = Column(Integer, nullable=True, comment='最近点的分析数据id,用于查找中间点')
    birs_creator = Column(String(255), nullable=True, comment='创建人')
    birs_updator = Column(String(255), nullable=True, comment='更新人')

    def to_dict(self):
        """Convert the object to a dictionary"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if hasattr(value, 'isoformat'):  # Handle datetime values
                value = value.isoformat()
            elif hasattr(value, 'quantize'):  # Handle Decimal values
                value = float(value)
            result[column.name] = value
        return result

    def to_json(self):
        """Convert the object to a JSON string"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


# RoadSegmentManager class for handling operations
class RoadSegmentInfoManager:
    def __init__(self, connection_string):
        # Create a database connection and session
        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def get_road_segment(self, limit: int = None):
        """Get a list of road segments"""
        session = self.Session()
        try:
            query = session.query(RoadSegmentInfoModel)
            if limit is not None:
                query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def insert_road_segment(self, data_dict):
        """Insert a new road segment record"""
        session = self.Session()
        try:
            # Create a RoadSegmentModel instance
            road_segment = RoadSegmentInfoModel(**data_dict)

            # Add the instance to the session
            session.add(road_segment)

            # Commit the transaction
            session.commit()

            # Return the ID of the newly inserted record
            return road_segment.id
        except Exception as e:
            session.rollback()  # Rollback if an error occurs
            print(f"Error inserting data: {e}")
            return None
        finally:
            session.close()

    def road_segment_query(self, filters: dict = None, limit: int = 100, offset: int = 0):
        """
        Dynamically construct a SQLAlchemy query based on filters.
        :param filters: Dictionary of filter conditions like {"bir_id": 3, "birs_tag_id": "Tag1"}
        :param limit: Number of records to retrieve
        :param offset: Offset for pagination
        :return: List of query results
        """
        filters = filters or {}
        session = self.Session()
        try:
            query = session.query(RoadSegmentInfoModel)

            # Dynamically add filter conditions
            for field, value in filters.items():
                col = getattr(RoadSegmentInfoModel, field, None)
                if col is not None and value is not None:
                    query = query.filter(col == value)
            print("Generated SQL:")
            print("SQL:", str(query.statement.compile(compile_kwargs={"literal_binds": True})))
            query = query.offset(offset).limit(limit)
            return query.all()
        finally:
            session.close()
