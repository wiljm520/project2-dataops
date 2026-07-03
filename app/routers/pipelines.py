from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.crud import create_pipeline, get_pipelines, get_pipeline_by_id, create_execution, get_executions_by_pipeline, update_pipeline, delete_pipeline
from app.models.schemas import PipelineCreate, PipelineOut, ExecutionOut, PipelineUpdate
from app.services.pipeline_executor import execute_pipeline
from fastapi.responses import HTMLResponse
import threading
from app.services.scheduler import schedule_pipeline, unschedule_pipeline
from fastapi import Query

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/pipelines/ui", response_class=HTMLResponse)
def pipelines_ui():
    html = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Pipeline 编排</title>
        <style>
            * { box-sizing: border-box; margin: 0; padding: 0; }
            body { font-family: 'Microsoft YaHei', sans-serif; background: #f0f2f5; padding: 20px; }
            .container { max-width: 1200px; margin: 0 auto; }
            .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
            .header h1 { color: #1a73e8; }
            .btn { padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
            .btn-primary { background: #1a73e8; color: white; }
            .btn-primary:hover { background: #1557b0; }
            .btn-success { background: #34a853; color: white; }
            .btn-success:hover { background: #2d9249; }
            .btn-danger { background: #ea4335; color: white; }
            .btn-danger:hover { background: #c5221f; }
            .card { background: white; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); padding: 20px; margin-bottom: 20px; }
            table { width: 100%; border-collapse: collapse; }
            th { background: #f8f9fa; padding: 12px 10px; text-align: left; font-weight: 600; border-bottom: 2px solid #ddd; }
            td { padding: 12px 10px; border-bottom: 1px solid #eee; }
            tr:hover { background: #f0f7ff; }
            .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.5); justify-content: center; align-items: center; z-index: 999; }
            .modal-content { background: white; border-radius: 12px; padding: 30px; width: 700px; max-height: 80vh; overflow-y: auto; }
            .modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
            .close { font-size: 24px; cursor: pointer; color: #888; }
            .form-group { margin-bottom: 15px; }
            .form-group label { display: block; margin-bottom: 5px; font-weight: 500; }
            .form-group input, .form-group textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 6px; font-size: 14px; }
            .node-item { background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 10px; }
            .node-item .remove-node { float: right; color: #ea4335; cursor: pointer; }
            .edge-list { margin-top: 10px; }
            .execution-history { margin-top: 10px; }
            .execution-history table { font-size: 0.9em; }
            .badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 0.8em; }
            .badge-success { background: #e6f4ea; color: #34a853; }
            .badge-failed { background: #fce8e6; color: #ea4335; }
            .badge-pending { background: #fef7e0; color: #f9ab00; }
            .badge-running { background: #e8f0fe; color: #1a73e8; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🚀 Pipeline 编排</h1>
                <button class="btn btn-primary" onclick="openCreateModal()">+ 新建 Pipeline</button>
            </div>

            <!-- Pipeline 列表 -->
            <div class="card">
                <table id="pipelineTable">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>名称</th>
                            <th>描述</th>
                            <th>节点数</th>
                            <th>版本</th>
                            <th>状态</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody id="pipelineList"></tbody>
                </table>
            </div>

            <!-- 创建 Pipeline 模态框 -->
            <div id="createModal" class="modal">
                <div class="modal-content">
                    <div class="modal-header">
                        <h2>新建 Pipeline</h2>
                        <span class="close" onclick="closeCreateModal()">&times;</span>
                    </div>
                    <div class="form-group">
                        <label>名称</label>
                        <input type="text" id="pipelineName" placeholder="例如：daily_report">
                    </div>
                    <div class="form-group">
                        <label>描述</label>
                        <textarea id="pipelineDesc" rows="2" placeholder="描述这个 Pipeline 的作用"></textarea>
                    </div>
                    <div class="form-group">
                        <label>节点定义</label>
                        <div id="nodesContainer">
                            <div class="node-item">
                                <span class="remove-node" onclick="removeNode(this)">✕</span>
                                <div style="display:grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px;">
                                    <input type="text" class="node-id" placeholder="节点ID (如 node1)" value="node1">
                                    <select class="node-type">
                                        <option value="sql">SQL 查询</option>
                                        <option value="export">导出</option>
                                        <option value="quality_check">质量检查</option>
                                        <option value="notify">通知</option>
                                    </select>
                                    <input type="text" class="node-label" placeholder="标签" value="查询数据">
                                </div>
                                <div class="form-group" style="margin-top:10px;">
                                    <label>配置 (JSON)</label>
                                    <textarea class="node-config" rows="2" placeholder='{"query":"SELECT * FROM datasources"}'></textarea>
                                </div>
                            </div>
                        </div>
                        <button class="btn btn-primary" onclick="addNode()" style="margin-top:10px;">+ 添加节点</button>
                    </div>
                    <div class="form-group">
                        <label>边 (依赖关系)</label>
                        <div id="edgesContainer">
                            <div style="display:flex; gap:10px; margin-bottom:5px;">
                                <input type="text" class="edge-source" placeholder="来源节点ID" value="node1" style="width:120px;">
                                <span>→</span>
                                <input type="text" class="edge-target" placeholder="目标节点ID" value="node2" style="width:120px;">
                                <button class="btn btn-danger" onclick="this.parentElement.remove()" style="padding:5px 10px;">删除</button>
                            </div>
                        </div>
                        <button class="btn btn-primary" onclick="addEdge()" style="margin-top:5px;">+ 添加边</button>
                    </div>
                    <button class="btn btn-success" onclick="createPipeline()" style="width:100%; margin-top:15px;">创建 Pipeline</button>
                </div>
            </div>

            <!-- 执行历史模态框 -->
            <div id="historyModal" class="modal">
                <div class="modal-content" style="width: 850px;">
                    <div class="modal-header">
                        <h2>执行历史</h2>
                        <span class="close" onclick="closeHistoryModal()">&times;</span>
                    </div>
                    <div id="historyContent"></div>
                </div>
            </div>
        </div>

        <script>
            // ---------- 加载 Pipeline 列表 ----------
            async function loadPipelines() {
                const resp = await fetch('/api/v1/pipelines');
                const pipelines = await resp.json();
                const tbody = document.getElementById('pipelineList');
                tbody.innerHTML = '';
                pipelines.forEach(p => {
                    const nodeCount = p.nodes_json ? p.nodes_json.length : 0;
                    const activeBadge = p.is_active ? '<span class="badge badge-success">活跃</span>' : '<span class="badge badge-pending">停用</span>';
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${p.id}</td>
                        <td><strong>${p.name}</strong></td>
                        <td>${p.description || '-'}</td>
                        <td>${nodeCount}</td>
                        <td>v${p.version}</td>
                        <td>${activeBadge}</td>
                        <td>
                            <button class="btn btn-success" onclick="executePipeline(${p.id})" style="padding:5px 10px; font-size:12px;">▶ 执行</button>
                            <button class="btn btn-primary" onclick="viewHistory(${p.id})" style="padding:5px 10px; font-size:12px;">📜 历史</button>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });
            }

            // ---------- 创建 Pipeline ----------
            function openCreateModal() {
                document.getElementById('createModal').style.display = 'flex';
            }
            function closeCreateModal() {
                document.getElementById('createModal').style.display = 'none';
            }
            function addNode() {
                const container = document.getElementById('nodesContainer');
                const idx = container.children.length + 1;
                const div = document.createElement('div');
                div.className = 'node-item';
                div.innerHTML = `
                    <span class="remove-node" onclick="removeNode(this)">✕</span>
                    <div style="display:grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px;">
                        <input type="text" class="node-id" placeholder="节点ID" value="node${idx}">
                        <select class="node-type">
                            <option value="sql">SQL 查询</option>
                            <option value="export">导出</option>
                            <option value="quality_check">质量检查</option>
                            <option value="notify">通知</option>
                        </select>
                        <input type="text" class="node-label" placeholder="标签" value="">
                    </div>
                    <div class="form-group" style="margin-top:10px;">
                        <label>配置 (JSON)</label>
                        <textarea class="node-config" rows="2" placeholder='{}'></textarea>
                    </div>
                `;
                container.appendChild(div);
            }
            function removeNode(el) {
                el.parentElement.remove();
            }
            function addEdge() {
                const container = document.getElementById('edgesContainer');
                const div = document.createElement('div');
                div.style.display = 'flex';
                div.style.gap = '10px';
                div.style.marginBottom = '5px';
                div.innerHTML = `
                    <input type="text" class="edge-source" placeholder="来源节点ID" style="width:120px;">
                    <span>→</span>
                    <input type="text" class="edge-target" placeholder="目标节点ID" style="width:120px;">
                    <button class="btn btn-danger" onclick="this.parentElement.remove()" style="padding:5px 10px;">删除</button>
                `;
                container.appendChild(div);
            }
            async function createPipeline() {
                const name = document.getElementById('pipelineName').value.trim();
                if (!name) { alert('请输入名称'); return; }
                const description = document.getElementById('pipelineDesc').value.trim();

                // 收集节点
                const nodeItems = document.querySelectorAll('.node-item');
                const nodes = [];
                nodeItems.forEach(item => {
                    const id = item.querySelector('.node-id').value.trim();
                    const type = item.querySelector('.node-type').value;
                    const label = item.querySelector('.node-label').value.trim();
                    let config = {};
                    try {
                        config = JSON.parse(item.querySelector('.node-config').value || '{}');
                    } catch(e) { config = {}; }
                    nodes.push({ id, type, label, config });
                });

                // 收集边
                const edgeRows = document.querySelectorAll('#edgesContainer > div');
                const edges = [];
                edgeRows.forEach(row => {
                    const source = row.querySelector('.edge-source').value.trim();
                    const target = row.querySelector('.edge-target').value.trim();
                    if (source && target) edges.push({ source, target });
                });

                const body = { name, description, nodes, edges };
                try {
                    const resp = await fetch('/api/v1/pipelines', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(body)
                    });
                    if (!resp.ok) {
                        const err = await resp.json();
                        alert('创建失败: ' + (err.detail || '未知错误'));
                        return;
                    }
                    alert('创建成功');
                    closeCreateModal();
                    loadPipelines();
                } catch(e) {
                    alert('网络错误: ' + e.message);
                }
            }

            // ---------- 执行 Pipeline ----------
            async function executePipeline(id) {
                if (!confirm('确定要执行 Pipeline #' + id + ' 吗？')) return;
                try {
                    const resp = await fetch(`/api/v1/pipelines/${id}/execute`, { method: 'POST' });
                    if (!resp.ok) {
                        const err = await resp.json();
                        alert('执行失败: ' + (err.detail || '未知错误'));
                        return;
                    }
                    alert('执行已触发，请稍后查看历史');
                    loadPipelines();
                } catch(e) {
                    alert('网络错误: ' + e.message);
                }
            }

            // ---------- 查看执行历史 ----------
            async function viewHistory(id) {
                const modal = document.getElementById('historyModal');
                modal.style.display = 'flex';
                const content = document.getElementById('historyContent');
                content.innerHTML = '<p style="color:#888;">加载中...</p>';
                try {
                    const resp = await fetch(`/api/v1/pipelines/${id}/executions`);
                    const executions = await resp.json();
                    if (executions.length === 0) {
                        content.innerHTML = '<p style="color:#888;">暂无执行记录</p>';
                        return;
                    }
                    let html = `<table>
                        <thead><tr>
                            <th>执行ID</th>
                            <th>状态</th>
                            <th>开始时间</th>
                            <th>结束时间</th>
                            <th>结果</th>
                        </tr></thead><tbody>`;
                    executions.forEach(ex => {
                        const statusClass = ex.status === 'success' ? 'badge-success' : (ex.status === 'failed' ? 'badge-failed' : (ex.status === 'running' ? 'badge-running' : 'badge-pending'));
                        const resultStr = ex.result_json ? JSON.stringify(ex.result_json, null, 2) : '-';
                        html += `<tr>
                            <td>${ex.id}</td>
                            <td><span class="badge ${statusClass}">${ex.status}</span></td>
                            <td>${ex.started_at || '-'}</td>
                            <td>${ex.finished_at || '-'}</td>
                            <td><pre style="max-height:150px; overflow:auto; font-size:0.85em;">${resultStr}</pre></td>
                        </tr>`;
                    });
                    html += '</tbody></table>';
                    content.innerHTML = html;
                } catch(e) {
                    content.innerHTML = '<p style="color:#ea4335;">加载失败: ' + e.message + '</p>';
                }
            }
            function closeHistoryModal() {
                document.getElementById('historyModal').style.display = 'none';
            }

            // 点击模态框外部关闭
            window.onclick = function(event) {
                const modals = document.getElementsByClassName('modal');
                for (let m of modals) {
                    if (event.target === m) m.style.display = 'none';
                }
            };

            // 初始化
            loadPipelines();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@router.post("/pipelines", response_model=PipelineOut)
def add_pipeline(pipeline: PipelineCreate, db: Session = Depends(get_db)):
    return create_pipeline(db, pipeline)

@router.get("/pipelines", response_model=list[PipelineOut])
def list_pipelines(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    return get_pipelines(db, skip, limit)

@router.get("/pipelines/{pipeline_id}", response_model=PipelineOut)
def get_pipeline(pipeline_id: int, db: Session = Depends(get_db)):
    p = get_pipeline_by_id(db, pipeline_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return p

@router.post("/pipelines/{pipeline_id}/execute", response_model=ExecutionOut)
def execute_pipeline_endpoint(pipeline_id: int, db: Session = Depends(get_db)):
    p = get_pipeline_by_id(db, pipeline_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    exec_obj = create_execution(db, pipeline_id)
    # 异步执行
    thread = threading.Thread(target=execute_pipeline, args=(pipeline_id, exec_obj.id))
    thread.start()
    return exec_obj

@router.get("/pipelines/{pipeline_id}/executions", response_model=list[ExecutionOut])
def list_executions(pipeline_id: int, db: Session = Depends(get_db)):
    return get_executions_by_pipeline(db, pipeline_id)

@router.put("/pipelines/{pipeline_id}", response_model=PipelineOut)
def update_pipeline_endpoint(pipeline_id: int, pipeline: PipelineUpdate, db: Session = Depends(get_db)):
    p = get_pipeline_by_id(db, pipeline_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    updates = pipeline.dict(exclude_unset=True)
    # 处理 nodes 和 edges 的转换
    if "nodes" in updates:
        updates["nodes_json"] = [n.dict() for n in updates.pop("nodes")]
    if "edges" in updates:
        updates["edges_json"] = [e.dict() for e in updates.pop("edges")]
    updated = update_pipeline(db, pipeline_id, updates)
    return updated

@router.delete("/pipelines/{pipeline_id}")
def delete_pipeline_endpoint(pipeline_id: int, db: Session = Depends(get_db)):
    p = delete_pipeline(db, pipeline_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return {"message": "Pipeline deleted"}

@router.post("/pipelines/{pipeline_id}/schedule")
def set_schedule(pipeline_id: int, cron: str = Query(...), db: Session = Depends(get_db)):
    p = get_pipeline_by_id(db, pipeline_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return schedule_pipeline(pipeline_id, cron)

@router.delete("/pipelines/{pipeline_id}/schedule")
def remove_schedule(pipeline_id: int):
    return unschedule_pipeline(pipeline_id)