"""Stage 7: SQLite Persistence Layer for BizPilot AI.

Stores founder projects, generated reports (analytics, finance, strategy,
RAG citations), follow-up chat history, and checkable 90-day roadmap tasks
in data/bizpilot.db.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from src.config import DB_PATH


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _connect(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create tables if they do not exist."""
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                business_idea TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                budget_inr REAL NOT NULL,
                target_audience TEXT NOT NULL,
                gender TEXT NOT NULL DEFAULT 'All',
                platform TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                analytics_json TEXT NOT NULL,
                finance_json TEXT NOT NULL,
                strategy_json TEXT NOT NULL,
                citations_json TEXT NOT NULL,
                provider_used TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                content TEXT NOT NULL,
                citations_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS roadmap_tasks (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                week_label TEXT NOT NULL,
                phase TEXT NOT NULL DEFAULT 'Launch',
                task_title TEXT NOT NULL,
                owner TEXT NOT NULL DEFAULT 'Founder',
                completed INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """
        )


def create_project(
    *,
    title: str,
    business_idea: str,
    category: str,
    location: str,
    budget_inr: float,
    target_audience: str = "18-25",
    gender: str = "All",
    platform: str = "Instagram",
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    init_db(db_path)
    pid = str(uuid.uuid4())
    now = _now_iso()
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO projects (
                id, title, business_idea, category, location, budget_inr,
                target_audience, gender, platform, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (pid, title.strip(), business_idea.strip(), category.strip(), location.strip(), float(budget_inr), target_audience.strip(), gender.strip(), platform.strip(), now, now),
        )
    return {
        "id": pid,
        "title": title.strip(),
        "business_idea": business_idea.strip(),
        "category": category.strip(),
        "location": location.strip(),
        "budget_inr": float(budget_inr),
        "target_audience": target_audience.strip(),
        "gender": gender.strip(),
        "platform": platform.strip(),
        "created_at": now,
        "updated_at": now,
    }


def list_projects(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                   EXISTS(SELECT 1 FROM reports r WHERE r.project_id = p.id) AS has_report
            FROM projects p
            ORDER BY p.updated_at DESC
            """
        ).fetchall()
    return [
        {**dict(r), "has_report": bool(r["has_report"])}
        for r in rows
    ]


def save_report(
    *,
    project_id: str,
    analytics: dict[str, Any],
    finance: dict[str, Any],
    strategy: dict[str, Any],
    citations: list[dict[str, Any]],
    provider_used: str,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    init_db(db_path)
    rid = str(uuid.uuid4())
    now = _now_iso()

    with _connect(db_path) as conn:
        row = conn.execute("SELECT COALESCE(MAX(version), 0) AS max_v FROM reports WHERE project_id = ?", (project_id,)).fetchone()
        version = int(row["max_v"]) + 1
        conn.execute(
            """
            INSERT INTO reports (
                id, project_id, analytics_json, finance_json, strategy_json,
                citations_json, provider_used, version, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rid,
                project_id,
                json.dumps(analytics, ensure_ascii=False),
                json.dumps(finance, ensure_ascii=False),
                json.dumps(strategy, ensure_ascii=False),
                json.dumps(citations, ensure_ascii=False),
                provider_used,
                version,
                now,
            ),
        )

        # Seed checkable 90-day roadmap tasks if provided in strategy
        roadmap = strategy.get("roadmap_90_days", [])
        if isinstance(roadmap, list) and roadmap:
            conn.execute("DELETE FROM roadmap_tasks WHERE project_id = ?", (project_id,))
            order_idx = 0
            for block in roadmap:
                week_lbl = str(block.get("week_range") or block.get("week") or f"Phase {order_idx + 1}")
                phase = str(block.get("phase") or block.get("focus") or "Launch")
                tasks = block.get("tasks") or []
                if isinstance(tasks, str):
                    tasks = [tasks]
                for t in tasks:
                    task_title = t.get("title") if isinstance(t, dict) else str(t)
                    owner = t.get("owner", "Founder") if isinstance(t, dict) else "Founder"
                    conn.execute(
                        """
                        INSERT INTO roadmap_tasks (
                            id, project_id, week_label, phase, task_title, owner, completed, sort_order, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (str(uuid.uuid4()), project_id, week_lbl, phase, task_title, owner, order_idx, now),
                    )
                    order_idx += 1

        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))

    return {"id": rid, "project_id": project_id, "version": version, "provider_used": provider_used, "created_at": now}


def add_chat_message(
    *,
    project_id: str,
    role: str,
    content: str,
    citations: list[dict[str, Any]] | None = None,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    init_db(db_path)
    mid = str(uuid.uuid4())
    now = _now_iso()
    cits = citations or []
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO chat_messages (id, project_id, role, content, citations_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (mid, project_id, role, content, json.dumps(cits, ensure_ascii=False), now),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
    return {"id": mid, "project_id": project_id, "role": role, "content": content, "citations": cits, "created_at": now}


def toggle_roadmap_task(task_id: str, completed: bool, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    init_db(db_path)
    now = _now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            "UPDATE roadmap_tasks SET completed = ?, updated_at = ? WHERE id = ?",
            (1 if completed else 0, now, task_id),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM roadmap_tasks WHERE id = ?", (task_id,)).fetchone()
    d = dict(row)
    d["completed"] = bool(d["completed"])
    return d


def rename_project(project_id: str, title: str, db_path: Path = DB_PATH) -> bool:
    init_db(db_path)
    now = _now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute("UPDATE projects SET title = ?, updated_at = ? WHERE id = ?", (title.strip(), now, project_id))
    return cur.rowcount > 0


def delete_project(project_id: str, db_path: Path = DB_PATH) -> bool:
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    return cur.rowcount > 0


def get_project_detail(project_id: str, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    init_db(db_path)
    with _connect(db_path) as conn:
        proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not proj:
            return None

        rep = conn.execute(
            "SELECT * FROM reports WHERE project_id = ? ORDER BY version DESC LIMIT 1",
            (project_id,),
        ).fetchone()

        msgs = conn.execute(
            "SELECT * FROM chat_messages WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        ).fetchall()

        tasks = conn.execute(
            "SELECT * FROM roadmap_tasks WHERE project_id = ? ORDER BY sort_order ASC",
            (project_id,),
        ).fetchall()

    report_data = None
    if rep:
        report_data = {
            "id": rep["id"],
            "version": rep["version"],
            "provider_used": rep["provider_used"],
            "created_at": rep["created_at"],
            "analytics": json.loads(rep["analytics_json"]),
            "finance": json.loads(rep["finance_json"]),
            "strategy": json.loads(rep["strategy_json"]),
            "citations": json.loads(rep["citations_json"]),
        }

    return {
        "project": dict(proj),
        "report": report_data,
        "chat_messages": [
            {
                "id": m["id"],
                "role": m["role"],
                "content": m["content"],
                "citations": json.loads(m["citations_json"]),
                "created_at": m["created_at"],
            }
            for m in msgs
        ],
        "roadmap_tasks": [
            {**dict(t), "completed": bool(t["completed"])}
            for t in tasks
        ],
    }
