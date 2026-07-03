from typing import List, Dict
from collections import deque
from app.db.session import SessionLocal
from app.db.crud import update_execution
from app.models.orm import Pipeline
from app.services.node_executors import execute_sql_node, execute_export_node, execute_quality_check_node
import json
import traceback
from datetime import datetime, timezone

def execute_pipeline(pipeline_id: int, execution_id: int):
    """在后台线程中执行 Pipeline"""
    print(f"[Pipeline Executor] Starting pipeline {pipeline_id}, execution {execution_id}")
    db = SessionLocal()
    try:
        pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
        if not pipeline:
            print(f"[Pipeline Executor] Pipeline {pipeline_id} not found")
            update_execution(db, execution_id, "failed", {"error": "Pipeline not found"})
            return
        
        nodes = pipeline.nodes_json
        edges = pipeline.edges_json
        print(f"[Pipeline Executor] Nodes: {json.dumps(nodes, indent=2, ensure_ascii=False)}")
        print(f"[Pipeline Executor] Edges: {json.dumps(edges, indent=2, ensure_ascii=False)}")
        
        # 构建邻接表并计算入度
        in_degree = {node["id"]: 0 for node in nodes}
        adj = {node["id"]: [] for node in nodes}
        for edge in edges:
            src, tgt = edge["source"], edge["target"]
            adj[src].append(tgt)
            in_degree[tgt] = in_degree.get(tgt, 0) + 1
        
        # 拓扑排序（Kahn算法）
        queue = deque([nid for nid, deg in in_degree.items() if deg == 0])
        sorted_nodes = []
        while queue:
            nid = queue.popleft()
            sorted_nodes.append(nid)
            for neighbor in adj[nid]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        if len(sorted_nodes) != len(nodes):
            error_msg = "Cycle detected in pipeline"
            print(f"[Pipeline Executor] {error_msg}")
            update_execution(db, execution_id, "failed", {"error": error_msg})
            return
        
        print(f"[Pipeline Executor] Topological order: {sorted_nodes}")
        update_execution(db, execution_id, "running")
        
        # 按拓扑顺序执行节点
        node_map = {node["id"]: node for node in nodes}
        results = {}
        previous_output = None
        for nid in sorted_nodes:
            node = node_map[nid]
            node_type = node.get("type", "sql")
            config = node.get("config", {})
            print(f"[Pipeline Executor] Executing node {nid} (type={node_type})")
            
            if node_type == "sql":
                # 从 config 中可选的 datasource_id 参数
                datasource_id = config.get("datasource_id")
                result = execute_sql_node(config, datasource_id=datasource_id)
            elif node_type == "export":
                result = execute_export_node(config, previous_output)
            elif node_type == "quality_check":
                result = execute_quality_check_node(config, previous_output)
            else:
                result = {"status": "success", "output": f"Node {nid} executed (unknown type)"}
            
            results[nid] = result
            if result.get("data"):
                previous_output = result
        
        print(f"[Pipeline Executor] All nodes executed. Results: {json.dumps(results, indent=2, ensure_ascii=False)}")
        update_execution(db, execution_id, "success", results)
        print(f"[Pipeline Executor] Execution {execution_id} completed successfully")
        
    except Exception as e:
        error_msg = f"Exception: {str(e)}\n{traceback.format_exc()}"
        print(f"[Pipeline Executor] Error: {error_msg}")
        try:
            update_execution(db, execution_id, "failed", {"error": error_msg})
        except Exception as inner_e:
            print(f"[Pipeline Executor] Failed to update execution status: {inner_e}")
    finally:
        db.close()
        print(f"[Pipeline Executor] DB session closed for execution {execution_id}")