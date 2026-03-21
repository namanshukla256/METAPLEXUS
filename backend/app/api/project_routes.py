from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.db.models import User
from app.schemas.projects import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.projects import (
    create_project,
    delete_project,
    get_project,
    list_projects,
    update_project,
)

project_router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@project_router.get("", response_model=ProjectListResponse)
def projects_list(
    session: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectListResponse:
    return list_projects(session, user.id)


@project_router.post("", response_model=ProjectResponse, status_code=201)
def projects_create(
    body: ProjectCreate,
    session: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectResponse:
    return create_project(
        session,
        user_id=user.id,
        name=body.name,
        handle=body.handle,
        description=body.description,
    )


@project_router.get("/{project_id}", response_model=ProjectResponse)
def projects_detail(
    project_id: int,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ProjectResponse:
    return get_project(session, project_id)


@project_router.put("/{project_id}", response_model=ProjectResponse)
def projects_update(
    project_id: int,
    body: ProjectUpdate,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ProjectResponse:
    return update_project(session, project_id, name=body.name, description=body.description)


@project_router.delete("/{project_id}", status_code=204)
def projects_delete(
    project_id: int,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> None:
    delete_project(session, project_id)
