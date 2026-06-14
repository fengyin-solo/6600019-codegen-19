from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from typing import Optional
from app.services.seismic_service import (
    process_waveform,
    get_review_tasks,
    get_review_task_by_id,
    update_review_task,
    get_review_stats,
    create_review_tasks,
    DEFAULT_LOW_CONFIDENCE_THRESHOLD,
)
from app.models.schemas import ReviewTask, ReviewTaskUpdate, PhasePick

router = APIRouter()


@router.post("/waveform/upload")
async def upload_waveform(
    file: UploadFile = File(...),
    confidence_threshold: float = Query(DEFAULT_LOW_CONFIDENCE_THRESHOLD, description="低置信度阈值"),
):
    """Upload SAC/miniSEED file and run analysis."""
    content = await file.read()
    result = process_waveform(content, file.filename or "unknown", confidence_threshold=confidence_threshold)
    return result


@router.get("/waveform/stations")
def get_stations():
    """Get station list."""
    return [
        {"id": "STA01", "name": "BJI", "latitude": 39.9, "longitude": 116.4, "elevation": 45},
        {"id": "STA02", "name": "SSE", "latitude": 31.2, "longitude": 121.5, "elevation": 10},
    ]


@router.get("/waveform/events")
def get_events():
    """Get seismic event catalog."""
    return [
        {"id": "1", "magnitude": 4.2, "depth": 12.5, "origin_time": "2025-01-15T08:23:41Z", "location": "四川雅安"},
        {"id": "2", "magnitude": 3.8, "depth": 8.3, "origin_time": "2025-01-14T14:12:05Z", "location": "云南大理"},
    ]


@router.post("/review-tasks/from-picks")
def create_tasks_from_picks(
    picks: list[PhasePick],
    filename: Optional[str] = None,
    station_id: Optional[str] = None,
    event_id: Optional[str] = None,
    confidence_threshold: float = Query(DEFAULT_LOW_CONFIDENCE_THRESHOLD, description="低置信度阈值"),
):
    """从给定的拾取结果中批量创建低置信度复核任务。"""
    picks_dict = [p.model_dump() for p in picks]
    tasks = create_review_tasks(picks_dict, filename=filename, station_id=station_id,
                                 event_id=event_id, confidence_threshold=confidence_threshold)
    return {"created": len(tasks), "tasks": tasks}


@router.get("/review-tasks")
def list_review_tasks(status: Optional[str] = Query(None, description="按状态筛选: pending/confirmed/rejected/modified")):
    """获取复核任务列表，可按状态筛选。"""
    tasks = get_review_tasks(status=status)
    return {"count": len(tasks), "tasks": tasks}


@router.get("/review-tasks/stats")
def review_task_stats():
    """获取复核任务统计信息。"""
    return get_review_stats()


@router.get("/review-tasks/{task_id}")
def get_single_review_task(task_id: str):
    """获取单个复核任务详情。"""
    task = get_review_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found")
    return task


@router.patch("/review-tasks/{task_id}")
def update_task(task_id: str, update: ReviewTaskUpdate):
    """更新复核任务状态（确认/驳回/修改）。"""
    task = update_review_task(
        task_id,
        status=update.status,
        reviewer_note=update.reviewer_note,
        modified_time=update.modified_time,
        modified_type=update.modified_type,
    )
    if not task:
        raise HTTPException(status_code=404, detail="Review task not found")
    return task
