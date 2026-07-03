from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timezone

Base = declarative_base()

class DataSource(Base):
    __tablename__ = "datasources"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False)
    db_type = Column(String(16), default="mysql")
    host = Column(String(128))
    port = Column(Integer, default=3306)
    user = Column(String(64))
    password = Column(String(128))
    database = Column(String(64))
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.now(timezone.utc))

class TableMeta(Base):
    __tablename__ = "table_metas"
    id = Column(Integer, primary_key=True, index=True)
    datasource_id = Column(Integer, nullable=False)
    table_name = Column(String(128))
    columns_json = Column(JSON)
    business_description = Column(Text)
    created_at = Column(DateTime, default=datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_query = Column(Text)
    generated_sql = Column(Text)
    result_summary = Column(Text)
    success = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now(timezone.utc))

class Pipeline(Base):
    __tablename__ = "pipelines"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    description = Column(Text)
    nodes_json = Column(JSON)
    edges_json = Column(JSON)
    version = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))

class PipelineExecution(Base):
    __tablename__ = "pipeline_executions"
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, nullable=False)
    status = Column(String(16), default="pending")
    result_json = Column(JSON)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now(timezone.utc))