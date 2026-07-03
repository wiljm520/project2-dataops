import MySQLdb
from typing import List, Dict

def extract_schema(host: str, port: int, user: str, password: str, database: str) -> List[Dict]:
    """从 MySQL 数据库提取所有表和字段信息"""
    conn = MySQLdb.connect(
        host=host, port=port, user=user, password=password,
        database=database, charset='utf8mb4'
    )
    cursor = conn.cursor()
    # 查询所有表
    cursor.execute("SELECT TABLE_NAME, TABLE_COMMENT FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = %s", (database,))
    tables = []
    for (table_name, table_comment) in cursor.fetchall():
        # 查询每个表的字段
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, COLUMN_COMMENT 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """, (database, table_name))
        columns = []
        for (col_name, col_type, col_comment) in cursor.fetchall():
            columns.append({
                "name": col_name,
                "type": col_type,
                "comment": col_comment or ""
            })
        tables.append({
            "table_name": table_name,
            "columns": columns,
            "description": table_comment or ""
        })
    cursor.close()
    conn.close()
    return tables