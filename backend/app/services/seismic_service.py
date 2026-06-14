"""Seismic waveform processing service."""
import numpy as np
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional


_review_tasks: List[Dict[str, Any]] = []
DEFAULT_LOW_CONFIDENCE_THRESHOLD = 0.75


def generate_mock_waveform(duration: int = 60, sr: int = 100) -> Dict[str, Any]:
    """Generate synthetic seismic waveform with P and S arrivals."""
    n = sr * duration
    t = np.linspace(0, duration, n)

    bhz = np.random.normal(0, 0.01, n)
    bhn = np.random.normal(0, 0.01, n)
    bhe = np.random.normal(0, 0.01, n)

    p_mask = (t > 10) & (t < 18)
    p_amp = 0.8 * np.exp(-((t[p_mask] - 12) ** 2) / 8)
    bhz[p_mask] += p_amp * np.sin(2 * np.pi * 8 * t[p_mask])

    s_mask = (t > 22) & (t < 40)
    s_amp = 1.5 * np.exp(-((t[s_mask] - 28) ** 2) / 30)
    bhe[s_mask] += s_amp * np.sin(2 * np.pi * 4 * t[s_mask])

    return {
        "time": t.tolist(),
        "bhz": bhz.tolist(),
        "bhn": bhn.tolist(),
        "bhe": bhe.tolist(),
        "samplingRate": sr,
    }


def sta_lta_pick(data: List[float], sr: int,
                 sta_sec: float = 1.0, lta_sec: float = 10.0,
                 threshold: float = 3.5) -> List[Dict[str, Any]]:
    """STA/LTA automatic phase picker."""
    arr = np.array(data)
    sta_len = int(sta_sec * sr)
    lta_len = int(lta_sec * sr)

    sq = arr ** 2
    sta = np.convolve(sq, np.ones(sta_len) / sta_len, mode='valid')
    lta = np.convolve(sq, np.ones(lta_len) / lta_len, mode='valid')

    min_len = min(len(sta), len(lta))
    sta = sta[:min_len]
    lta = lta[:min_len]

    ratio = np.where(lta > 0, sta / lta, 0)
    picks = []
    last_pick = -999

    for i in range(len(ratio)):
        if ratio[i] > threshold and (i / sr - last_pick) > 2:
            t = (i + lta_len) / sr
            picks.append({
                "id": f"pick_{i}",
                "type": "P" if not picks else "S",
                "time": round(t, 2),
                "confidence": round(min(1.0, ratio[i] / 10), 2),
                "method": "STA/LTA",
            })
            last_pick = t

    return picks


def filter_low_confidence_picks(picks: List[Dict[str, Any]],
                                 threshold: float = DEFAULT_LOW_CONFIDENCE_THRESHOLD) -> List[Dict[str, Any]]:
    """Filter picks with confidence below the given threshold."""
    return [p for p in picks if p["confidence"] < threshold]


def create_review_tasks(picks: List[Dict[str, Any]],
                         filename: Optional[str] = None,
                         station_id: Optional[str] = None,
                         event_id: Optional[str] = None,
                         confidence_threshold: float = DEFAULT_LOW_CONFIDENCE_THRESHOLD) -> List[Dict[str, Any]]:
    """Create review tasks for low-confidence picks."""
    low_conf_picks = filter_low_confidence_picks(picks, confidence_threshold)
    created = datetime.now(timezone.utc).isoformat()
    new_tasks = []
    for pick in low_conf_picks:
        task = {
            "id": f"review_{uuid.uuid4().hex[:12]}",
            "pick_id": pick["id"],
            "type": pick["type"],
            "time": pick["time"],
            "confidence": pick["confidence"],
            "method": pick["method"],
            "station_id": station_id,
            "event_id": event_id,
            "filename": filename,
            "status": "pending",
            "reviewer_note": None,
            "reviewed_at": None,
            "created_at": created,
        }
        _review_tasks.append(task)
        new_tasks.append(task)
    return new_tasks


def get_review_tasks(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """Get all review tasks, optionally filtered by status."""
    if status:
        return [t for t in _review_tasks if t["status"] == status]
    return list(_review_tasks)


def get_review_task_by_id(task_id: str) -> Optional[Dict[str, Any]]:
    """Get a single review task by its ID."""
    for t in _review_tasks:
        if t["id"] == task_id:
            return t
    return None


def update_review_task(task_id: str,
                        status: str,
                        reviewer_note: Optional[str] = None,
                        modified_time: Optional[float] = None,
                        modified_type: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Update the review status of a task."""
    task = get_review_task_by_id(task_id)
    if not task:
        return None
    task["status"] = status
    task["reviewer_note"] = reviewer_note
    task["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    if modified_time is not None:
        task["time"] = modified_time
    if modified_type is not None:
        task["type"] = modified_type
    return task


def get_review_stats() -> Dict[str, Any]:
    """Get review task statistics."""
    total = len(_review_tasks)
    pending = len([t for t in _review_tasks if t["status"] == "pending"])
    confirmed = len([t for t in _review_tasks if t["status"] == "confirmed"])
    rejected = len([t for t in _review_tasks if t["status"] == "rejected"])
    modified = len([t for t in _review_tasks if t["status"] == "modified"])
    return {
        "total": total,
        "pending": pending,
        "confirmed": confirmed,
        "rejected": rejected,
        "modified": modified,
    }


def process_waveform(file_bytes: bytes, filename: str,
                      confidence_threshold: float = DEFAULT_LOW_CONFIDENCE_THRESHOLD) -> Dict[str, Any]:
    """
    Process uploaded waveform file.
    In production, use ObsPy to read SAC/miniSEED:
        from obspy import read
        st = read(BytesIO(file_bytes))
    """
    waveform = generate_mock_waveform()
    picks = sta_lta_pick(waveform["bhz"], waveform["samplingRate"])
    review_tasks = create_review_tasks(picks, filename=filename, confidence_threshold=confidence_threshold)
    return {"waveform": waveform, "picks": picks, "review_tasks": review_tasks}
