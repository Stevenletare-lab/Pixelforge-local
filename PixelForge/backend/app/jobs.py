"""In-process job queue with one worker thread (controlled CPU/RAM use).

Jobs keep their callable so a failed or cancelled job can be retried.
"""
from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable

from backend.app.engine.video_engine import CancelledError

MAX_KEPT_JOBS = 100
ACTIVE = ("queued", "running")
RETRYABLE = ("failed", "cancelled")


@dataclass
class Job:
    id: str
    kind: str
    fn: Callable[["Job"], Any] | None = None
    meta: dict = field(default_factory=dict)
    status: str = "queued"  # queued | running | done | failed | cancelled
    progress: float = 0.0
    message: str = ""
    result: Any = None
    created: float = field(default_factory=time.time)
    cancel_event: threading.Event = field(default_factory=threading.Event)

    def public(self) -> dict:
        return {
            "job_id": self.id, "kind": self.kind, "status": self.status,
            "name": self.meta.get("name"), "progress": round(self.progress, 4),
            "message": self.message, "result": self.result,
            "retryable": self.status in RETRYABLE and self.fn is not None,
        }


class JobManager:
    def __init__(self, max_workers: int = 1) -> None:
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="pixelforge-job")
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def submit(self, kind: str, fn: Callable[[Job], Any], meta: dict | None = None) -> Job:
        job = Job(id=uuid.uuid4().hex, kind=kind, fn=fn, meta=dict(meta or {}))
        with self._lock:
            self._prune()
            self._jobs[job.id] = job
        self._pool.submit(self._run, job)
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_recent(self, limit: int = 50) -> list[Job]:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda j: j.created, reverse=True)
        return jobs[:limit]

    def has_active(self) -> bool:
        with self._lock:
            return any(j.status in ACTIVE for j in self._jobs.values())

    def cancel(self, job_id: str) -> Job | None:
        job = self.get(job_id)
        if job and job.status in ACTIVE:
            job.cancel_event.set()
            if job.status == "queued":
                job.status = "cancelled"
                job.message = "Dibatalkan."
        return job

    def retry(self, job_id: str) -> Job | None:
        """Re-run a failed or cancelled job as a new job. Returns None if not retryable."""
        job = self.get(job_id)
        if job is None or job.status not in RETRYABLE or job.fn is None:
            return None
        return self.submit(job.kind, job.fn, job.meta)

    def _run(self, job: Job) -> None:
        if job.cancel_event.is_set():
            job.status = "cancelled"
            job.message = "Dibatalkan."
            return
        job.status = "running"
        try:
            job.result = job.fn(job)
            job.status = "done"
            job.progress = 1.0
        except CancelledError:
            job.status = "cancelled"
            job.message = "Dibatalkan."
        except Exception as exc:  # errors are reported to the client, never crash the server
            job.status = "failed"
            job.message = str(exc) or exc.__class__.__name__

    def _prune(self) -> None:
        if len(self._jobs) < MAX_KEPT_JOBS:
            return
        finished = sorted((j for j in self._jobs.values() if j.status not in ACTIVE),
                          key=lambda j: j.created)
        for j in finished[: len(self._jobs) - MAX_KEPT_JOBS + 1]:
            self._jobs.pop(j.id, None)


jobs = JobManager(max_workers=1)
