from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.crud import create_datasource, get_datasources, get_datasource_by_id, save_table_metas, get_table_metas
from app.models.schemas import DataSourceCreate, DataSourceOut, TableMetaOut
from app.models.orm import DataSource  
from app.services.schema_extractor import extract_schema

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/datasources", response_model=DataSourceOut)
def add_datasource(ds: DataSourceCreate, db: Session = Depends(get_db)):
    existing = db.query(DataSource).filter(DataSource.name == ds.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="数据源名称已存在")
    return create_datasource(db, ds)

@router.get("/datasources", response_model=list[DataSourceOut])
def list_datasources(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    return get_datasources(db, skip, limit)

@router.post("/datasources/{ds_id}/sync-schema")
def sync_schema(ds_id: int, db: Session = Depends(get_db)):
    ds = get_datasource_by_id(db, ds_id)
    if not ds:
        raise HTTPException(status_code=404, detail="数据源不存在")
    tables = extract_schema(ds.host, ds.port, ds.user, ds.password, ds.database)
    save_table_metas(db, ds_id, tables)
    return {"message": f"同步完成，共 {len(tables)} 张表"}

@router.get("/datasources/{ds_id}/tables", response_model=list[TableMetaOut])
def list_tables(ds_id: int, db: Session = Depends(get_db)):
    return get_table_metas(db, ds_id)