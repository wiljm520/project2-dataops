from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Any

class DataSourceCreate(BaseModel):
    name: str
    db_type: str = "mysql"
    host: str
    port: int = 3306
    user: str
    password: str
    database: str
    description: Optional[str] = None

class DataSourceOut(BaseModel):
    id: int
    name: str
    db_type: str
    host: str
    port: int
    user: str
    database: str
    description: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class TableMetaOut(BaseModel):
    id: int
    datasource_id: int
    table_name: str
    columns_json: Any
    business_description: Optional[str]
    class Config:
        from_attributes = True

class AgentQuery(BaseModel):
    question: str
    datasource_id: int

class AgentResponse(BaseModel):
    sql: str
    result: Any
    explanation: str
    audit_id: int

# 节点定义
class NodeDef(BaseModel):
    id: str  # 节点唯一标识，如 "node1"
    type: str = "sql"  # sql, export, quality_check, notify
    label: str = ""
    config: dict = {}  # 根据不同节点类型有不同的配置

class EdgeDef(BaseModel):
    source: str
    target: str

class PipelineCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    nodes: List[NodeDef]
    edges: List[EdgeDef] = []

class PipelineOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    nodes_json: Any
    edges_json: Any
    version: int
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class ExecutionOut(BaseModel):
    id: int
    pipeline_id: int
    status: str
    result_json: Optional[Any]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    created_at: datetime
    class Config:
        from_attributes = True

class PipelineUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[List[NodeDef]] = None
    edges: Optional[List[EdgeDef]] = None
    is_active: Optional[bool] = None
    cron: Optional[str] = None
