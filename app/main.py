from fastapi import FastAPI, Response
from app.routers import datasources, agent, pipelines
from app.db.session import engine, SessionLocal
from app.models.orm import Base

# 创建表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="DataOps 效能平台 + DataAgent", version="0.1.0")

app.include_router(datasources.router, prefix="/api/v1", tags=["datasources"])
app.include_router(agent.router, prefix="/api/v1", tags=["agent"])
app.include_router(pipelines.router, prefix="/api/v1", tags=["pipelines"])

@app.get("/")
def root():
    return {"message": "DataOps Agent running"}

# 添加 favicon 图标
@app.get('/favicon.ico')
async def favicon():
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
        <rect width="32" height="32" rx="6" fill="#1a73e8"/>
        <text x="16" y="22" font-size="18" fill="white" text-anchor="middle" font-family="Arial">D</text>
    </svg>'''
    return Response(content=svg, media_type="image/svg+xml")