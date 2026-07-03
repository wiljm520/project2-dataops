from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.crud import create_audit_log
from app.models.schemas import AgentQuery, AgentResponse
from app.services.text2sql import build_schema_context, generate_sql, execute_sql

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/agent/query", response_model=AgentResponse)
def agent_query(query: AgentQuery, db: Session = Depends(get_db)):
    # 1. 构建 schema 上下文
    schema_ctx = build_schema_context(query.datasource_id)
    if not schema_ctx:
        raise HTTPException(status_code=400, detail="数据源未同步表结构，请先执行同步")
    
    # 2. 生成 SQL
    sql = generate_sql(query.question, schema_ctx, datasource_id=query.datasource_id)
    if sql == "无法生成SQL":
        raise HTTPException(status_code=400, detail="无法根据问题生成 SQL")
    
    # 3. 执行 SQL（只读）
    result, summary = execute_sql(sql, query.datasource_id)
    
    # 4. 记录审计日志
    audit = create_audit_log(db, query.question, sql, summary, success=(not summary.startswith("执行错误")))
    
    # 5. 返回结果
    explanation = f"根据您的查询，生成了以下 SQL：\n```sql\n{sql}\n```\n{summary}"
    return AgentResponse(sql=sql, result=result, explanation=explanation, audit_id=audit.id)

@router.get("/agent/chat", response_class=HTMLResponse)
def agent_chat_ui():
    html = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>DataAgent 智能查询</title>
        <style>
            body { font-family: 'Microsoft YaHei', sans-serif; background: #f0f2f5; padding: 20px; display: flex; justify-content: center; }
            .card { width: 900px; background: white; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); padding: 30px; }
            h1 { color: #1a73e8; border-bottom: 2px solid #1a73e8; padding-bottom: 10px; }
            .input-area { display: flex; gap: 10px; margin: 20px 0; }
            input[type=text] { flex: 1; padding: 12px; border: 1px solid #ddd; border-radius: 6px; font-size: 1em; }
            button { padding: 12px 24px; background: #1a73e8; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 1em; }
            button:hover { background: #1557b0; }
            .result-area { margin-top: 20px; }
            .sql-box { background: #1e1e1e; color: #d4d4d4; padding: 15px; border-radius: 6px; font-family: Consolas, monospace; font-size: 0.9em; white-space: pre-wrap; }
            .data-table { width: 100%; border-collapse: collapse; margin-top: 10px; }
            .data-table th { background: #f8f9fa; padding: 10px; text-align: left; border-bottom: 2px solid #ddd; }
            .data-table td { padding: 10px; border-bottom: 1px solid #eee; }
            .loading { color: #888; text-align: center; padding: 20px; }
            .error { color: #d93025; padding: 10px; background: #ffebee; border-radius: 6px; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🤖 DataAgent 智能查询</h1>
            <p style="color:#888;">输入自然语言问题，自动生成 SQL 并返回查询结果</p>
            <div class="input-area">
                <input type="text" id="question" placeholder="例如：列出所有数据源" onkeypress="if(event.key==='Enter') submitQuery()">
                <button onclick="submitQuery()">查询</button>
            </div>
            <div class="result-area" id="result"></div>
        </div>
        <script>
            async function submitQuery() {
                const question = document.getElementById('question').value.trim();
                if (!question) return;
                const resultDiv = document.getElementById('result');
                resultDiv.innerHTML = '<div class="loading">⏳ 正在查询...</div>';
                try {
                    const resp = await fetch('/api/v1/agent/query', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({question: question, datasource_id: 9})
                    });
                    if (!resp.ok) {
                        const err = await resp.json();
                        resultDiv.innerHTML = '<div class="error">❌ ' + (err.detail || '查询失败') + '</div>';
                        return;
                    }
                    const data = await resp.json();
                    let html = '<div class="sql-box">' + data.sql + '</div>';
                    if (data.result && data.result.length > 0) {
                        const cols = Object.keys(data.result[0]);
                        html += '<table class="data-table"><thead><tr>' + cols.map(c => '<th>' + c + '</th>').join('') + '</tr></thead><tbody>';
                        data.result.forEach(row => {
                            html += '<tr>' + cols.map(c => '<td>' + (row[c] || '') + '</td>').join('') + '</tr>';
                        });
                        html += '</tbody></table>';
                    } else {
                        html += '<p style="color:#888;">查询结果为空</p>';
                    }
                    resultDiv.innerHTML = html;
                } catch (e) {
                    resultDiv.innerHTML = '<div class="error">❌ 网络错误: ' + e.message + '</div>';
                }
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)