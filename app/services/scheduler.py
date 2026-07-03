from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.db.session import SessionLocal
from app.db.crud import create_execution
from app.services.pipeline_executor import execute_pipeline
import threading

scheduler = BackgroundScheduler()
scheduler.start()

def schedule_pipeline(pipeline_id: int, cron_expression: str):
    """添加或更新定时任务"""
    job_id = f"pipeline_{pipeline_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    trigger = CronTrigger.from_crontab(cron_expression)
    scheduler.add_job(
        func=run_pipeline_job,
        trigger=trigger,
        id=job_id,
        args=[pipeline_id],
        replace_existing=True
    )
    return {"message": f"Scheduled pipeline {pipeline_id} with cron '{cron_expression}'"}

def unschedule_pipeline(pipeline_id: int):
    job_id = f"pipeline_{pipeline_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        return {"message": "Unscheduled"}
    return {"message": "No schedule found"}

def run_pipeline_job(pipeline_id: int):
    db = SessionLocal()
    try:
        exec_obj = create_execution(db, pipeline_id)
        thread = threading.Thread(target=execute_pipeline, args=(pipeline_id, exec_obj.id))
        thread.start()
    finally:
        db.close()