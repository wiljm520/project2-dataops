from app.db.session import SessionLocal
from app.db.crud import get_datasource_by_id
import pymysql

def execute_sql_node(config: dict, datasource_id: int = None) -> dict:
    query = config.get("query", "")
    if not query:
        return {"status": "failed", "output": "No query provided"}
    if not datasource_id:
        # 模拟模式：返回假数据，使下游节点可以工作
        fake_data = [
            {"id": 1, "name": "模拟数据源1", "db_type": "mysql"},
            {"id": 2, "name": "模拟数据源2", "db_type": "postgresql"}
        ]
        return {"status": "success", "output": "Simulated SQL returned 2 rows", "data": fake_data}
    db = SessionLocal()
    ds = get_datasource_by_id(db, datasource_id)
    db.close()
    if not ds:
        return {"status": "failed", "output": "Datasource not found"}
    try:
        conn = pymysql.connect(host=ds.host, port=ds.port, user=ds.user, password=ds.password, database=ds.database, charset='utf8mb4')
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        result = [dict(zip(columns, row)) for row in rows]
        cursor.close()
        conn.close()
        return {"status": "success", "output": f"Returned {len(rows)} rows", "data": result}
    except Exception as e:
        return {"status": "failed", "output": str(e)}

def execute_export_node(config: dict, previous_output: dict = None) -> dict:
    destination = config.get("destination", "stdout")
    data = previous_output.get("data") if previous_output else None
    if not data:
        return {"status": "failed", "output": "No data to export"}
    import csv, io
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
    csv_content = output.getvalue()
    return {"status": "success", "output": f"Exported {len(data)} rows to {destination}", "csv": csv_content}

def execute_quality_check_node(config: dict, previous_output: dict = None) -> dict:
    data = previous_output.get("data") if previous_output else None
    if not data:
        return {"status": "success", "output": "No data to check"}
    issues = []
    for i, row in enumerate(data):
        for k, v in row.items():
            if v is None or v == '':
                issues.append(f"Row {i+1}, column '{k}' is empty")
    seen = set()
    for i, row in enumerate(data):
        row_tuple = tuple(row.values())
        if row_tuple in seen:
            issues.append(f"Duplicate row at index {i+1}")
        seen.add(row_tuple)
    if issues:
        return {"status": "warning", "output": f"Found {len(issues)} issues: " + "; ".join(issues[:5])}
    return {"status": "success", "output": "Quality check passed"}