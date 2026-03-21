from __future__ import annotations

import shutil
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.db.models import Job, Project
from app.schemas.projects import ProjectListResponse, ProjectResponse


def create_project(
    session: Session,
    *,
    user_id: int,
    name: str,
    handle: str,
    description: str | None = None,
) -> ProjectResponse:
    handle = handle.lower().strip()
    existing = session.execute(
        select(Project).where(Project.user_id == user_id, Project.handle == handle)
    ).scalar_one_or_none()
    if existing is not None:
        raise ApiError(
            status_code=409,
            code="handle_exists",
            message=f"A project with handle '{handle}' already exists.",
        )
    project = Project(
        user_id=user_id,
        name=name.strip(),
        handle=handle,
        description=description.strip() if description else None,
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return _to_response(session, project)


def list_projects(session: Session, user_id: int) -> ProjectListResponse:
    projects = session.execute(
        select(Project).where(Project.user_id == user_id).order_by(Project.name.asc())
    ).scalars().all()
    items = [_to_response(session, p) for p in projects]
    return ProjectListResponse(items=items, count=len(items))


def get_project(session: Session, project_id: int) -> ProjectResponse:
    project = session.execute(
        select(Project).where(Project.id == project_id)
    ).scalar_one_or_none()
    if project is None:
        raise ApiError(status_code=404, code="project_not_found", message="Project not found.")
    return _to_response(session, project)


def update_project(
    session: Session,
    project_id: int,
    *,
    name: str | None = None,
    description: str | None = None,
) -> ProjectResponse:
    project = session.execute(
        select(Project).where(Project.id == project_id)
    ).scalar_one_or_none()
    if project is None:
        raise ApiError(status_code=404, code="project_not_found", message="Project not found.")
    if name is not None:
        project.name = name.strip()
    if description is not None:
        project.description = description.strip() if description else None
    session.add(project)
    session.commit()
    session.refresh(project)
    return _to_response(session, project)


def delete_project(session: Session, project_id: int) -> None:
    project = session.execute(
        select(Project).where(Project.id == project_id)
    ).scalar_one_or_none()
    if project is None:
        raise ApiError(status_code=404, code="project_not_found", message="Project not found.")
    # Clean up job files on disk before cascade delete
    jobs = session.execute(select(Job).where(Job.project_id == project_id)).scalars().all()
    for job in jobs:
        job_dir = Path(job.original_input_dir).parent
        if job_dir.exists():
            shutil.rmtree(job_dir, ignore_errors=True)
    session.delete(project)
    session.commit()


def _to_response(session: Session, project: Project) -> ProjectResponse:
    job_count = session.execute(
        select(func.count(Job.id)).where(Job.project_id == project.id)
    ).scalar_one()
    return ProjectResponse(
        id=project.id,
        name=project.name,
        handle=project.handle,
        description=project.description,
        job_count=job_count,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )
