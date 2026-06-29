"""批量处理 + 任务状态跟踪(MVP:顺序处理,不引入 Celery)。
状态机: queued -> running -> done | review | error。"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from . import pipeline


@dataclass
class Task:
    task_id: str
    filename: str
    status: str = "queued"            # queued|running|done|review|error
    report: object = None
    page_imgs: object = None
    error: str = ""
    elapsed: float = 0.0

    @property
    def fields(self) -> int:
        return len(self.report.items) if self.report else 0

    @property
    def reviews(self) -> int:
        return len(self.report.review_items) if self.report else 0


@dataclass
class Batch:
    tasks: List[Task] = field(default_factory=list)

    def summary(self) -> dict:
        s = {"total": len(self.tasks), "done": 0, "review": 0, "error": 0}
        for t in self.tasks:
            if t.status in s:
                s[t.status] += 1
        return s


def run_one(path: str, oem: str, task_id: str) -> Task:
    t = Task(task_id, Path(path).name, status="running")
    t0 = time.time()
    try:
        if path.lower().endswith(".pdf"):
            t.report, t.page_imgs = pipeline.run_pdf(path, oem)
        else:
            t.report = pipeline.demo_run(path, oem)
        t.status = "review" if t.report.review_items else "done"
    except Exception as e:
        t.status = "error"; t.error = " ".join(str(e).split())[:100]
    t.elapsed = round(time.time() - t0, 2)
    return t


def run_batch(paths: List[str], oem: str) -> Batch:
    return Batch([run_one(p, oem, f"T{i+1:03d}") for i, p in enumerate(paths)])
