from openai import OpenAI
from app.config import LLM_API_KEY, LLM_MODEL, LLM_BASE_URL
from app.db.crud import get_table_metas
from app.db.session import SessionLocal
import MySQLdb

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

def build_schema_context(datasource_id: int) -> str:
    db = SessionLocal()
    metas = get_table_metas(db, datasource_id)
    db.close()
    lines = []
    for meta in metas:
        if not meta.columns_json:
            continue
        cols_desc = ", ".join([f"{c['name']} ({c['type']})" for c in meta.columns_json])
        desc = meta.business_description or ""
        lines.append(f"表名: {meta.table_name}\n  字段: {cols_desc}\n  说明: {desc}")
    context = "\n".join(lines)
    print(f"[DEBUG] schema_context:\n{context}")
    return context

def generate_sql(question: str, schema_context: str, datasource_id: int = None) -> str:
    ds_hint = ""
    if datasource_id:
        ds_hint = f"\n注意：当前查询针对的数据源 ID 是 {datasource_id}，请直接在 SQL 中使用 `datasource_id = {datasource_id}` 进行过滤。"
    
    prompt = f"""你是一个专业的 SQL 生成助手。请根据以下数据库表结构，将用户的自然语言问题转换为 SQL 查询语句。

重要规则：
1. 只生成 SELECT 查询，禁止 DDL/DML。
2. 仔细分析问题含义，只选择与问题相关的表。
3. **只能使用下面列出的表结构中明确存在的字段，不要使用不存在的字段。**
4. 使用标准 SQL 语法，注意保留字（如 `database`）需用反引号括起来。
5. 直接输出 SQL，不要任何额外文字。
{ds_hint}

数据库表结构：
{schema_context}

用户问题：{question}

SQL："""
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": "你是一个只输出 SQL 语句的助手，不要输出任何其他内容。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1,
        max_tokens=300
    )
    sql = response.choices[0].message.content.strip()
    print(f"[DEBUG] Generated SQL: {sql}")
    return sql

def execute_sql(sql: str, datasource_id: int) -> tuple:
    from app.db.crud import get_datasource_by_id
    from app.db.session import SessionLocal
    db = SessionLocal()
    ds = get_datasource_by_id(db, datasource_id)
    db.close()
    if not ds:
        return [], "数据源不存在"
    conn = MySQLdb.connect(
        host=ds.host, port=ds.port, user=ds.user, password=ds.password,
        database=ds.database, charset='utf8mb4'
    )
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        result = [dict(zip(columns, row)) for row in rows]
        summary = f"查询返回 {len(rows)} 行数据"
        return result, summary
    except Exception as e:
        return [], f"执行错误: {str(e)}"
    finally:
        cursor.close()
        conn.close()