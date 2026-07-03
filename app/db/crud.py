from sqlalchemy.orm import Session
from app.models.orm import DataSource, TableMeta, AuditLog, Pipeline, PipelineExecution
from app.models.schemas import DataSourceCreate, PipelineCreate
from datetime import datetime, timezone

def create_datasource(db: Session, ds: DataSourceCreate):
    obj = DataSource(**ds.dict())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def get_datasources(db: Session, skip: int = 0, limit: int = 10):
    return db.query(DataSource).offset(skip).limit(limit).all()

def get_datasource_by_id(db: Session, ds_id: int):
    return db.query(DataSource).filter(DataSource.id == ds_id).first()

def save_table_metas(db: Session, datasource_id: int, tables: list):
    for t in tables:
        meta = TableMeta(datasource_id=datasource_id, table_name=t["table_name"],
                         columns_json=t["columns"], business_description=t.get("description",""))
        db.add(meta)
    db.commit()

def get_table_metas(db: Session, datasource_id: int):
    return db.query(TableMeta).filter(TableMeta.datasource_id == datasource_id).all()

def create_audit_log(db: Session, query: str, sql: str, result: str, success: bool):
    log = AuditLog(user_query=query, generated_sql=sql, result_summary=result, success=success)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log

def create_pipeline(db: Session, pipeline: PipelineCreate):
    obj = Pipeline(
        name=pipeline.name,
        description=pipeline.description,
        nodes_json=[n.dict() for n in pipeline.nodes],
        edges_json=[e.dict() for e in pipeline.edges],
        version=1
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def get_pipelines(db: Session, skip: int = 0, limit: int = 20):
    return db.query(Pipeline).offset(skip).limit(limit).all()

def get_pipeline_by_id(db: Session, pid: int):
    return db.query(Pipeline).filter(Pipeline.id == pid).first()

def create_execution(db: Session, pipeline_id: int):
    exec_obj = PipelineExecution(pipeline_id=pipeline_id, status="pending")
    db.add(exec_obj)
    db.commit()
    db.refresh(exec_obj)
    return exec_obj

def update_execution(db: Session, exec_id: int, status: str, result: dict = None):
    exec_obj = db.query(PipelineExecution).filter(PipelineExecution.id == exec_id).first()
    if exec_obj:
        exec_obj.status = status
        if result:
            exec_obj.result_json = result
        if status in ("running",):
            exec_obj.started_at = datetime.now(timezone.utc)
        if status in ("success", "failed"):
            exec_obj.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(exec_obj)
    return exec_obj

def get_executions_by_pipeline(db: Session, pipeline_id: int):
    return db.query(PipelineExecution).filter(PipelineExecution.pipeline_id == pipeline_id).order_by(PipelineExecution.created_at.desc()).all()

def update_pipeline(db: Session, pipeline_id: int, updates: dict):
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        return None
    for key, value in updates.items():
        setattr(pipeline, key, value)
    pipeline.version += 1
    pipeline.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(pipeline)
    return pipeline

def delete_pipeline(db: Session, pipeline_id: int):
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        return None
    db.delete(pipeline)
    db.commit()
    return pipeline