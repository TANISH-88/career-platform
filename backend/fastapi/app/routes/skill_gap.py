from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.schemas.skill_gap import (
    CareerRoleSelectionRequest,
    CareerRolesResponse,
    CareerRoleSkillsResponse,
    SkillCatalogResponse,
    SkillGapResponse,
    ResumeSkillCandidateDecisionRequest,
    ResumeSkillCandidateItem,
    WorkspaceCareerRolesResponse,
    WorkspaceSkillItem,
    WorkspaceSkillStateRequest,
    WorkspaceSkillsResponse,
)
from app.services.auth_service import get_current_user
from app.services.skill_gap_service import (
    CareerRoleNotFoundError,
    CareerRoleNotSelectedError,
    CatalogVersionNotFoundError,
    InvalidCareerRoleSelectionError,
    ResumeSkillCandidateDecisionConflictError,
    ResumeSkillCandidateNotFoundError,
    SkillNotFoundError,
    get_career_role_skills,
    get_skill_catalog,
    get_workspace_career_roles,
    get_workspace_skill_gap,
    get_workspace_skills,
    list_career_roles,
    replace_workspace_career_roles,
    set_workspace_skill_state,
    delete_workspace_skill_state,
    confirm_resume_skill_candidate,
    delete_resume_skill_candidate,
    dismiss_resume_skill_candidate,
    list_resume_skill_candidates,
)
from app.services.workspace_service import WorkspaceNotFoundError

skill_gap_router = APIRouter(tags=["skill-gap"])


@skill_gap_router.get(
    "/workspaces/{workspace_id}/resume-skill-candidates",
    response_model=list[ResumeSkillCandidateItem],
)
def list_resume_skill_candidates_route(
    workspace_id: str,
    resume_version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return list_resume_skill_candidates(
            db=db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            resume_version_id=resume_version_id,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@skill_gap_router.post(
    "/workspaces/{workspace_id}/resume-skill-candidates/{candidate_id}/confirm",
    response_model=ResumeSkillCandidateItem,
)
def confirm_resume_skill_candidate_route(
    workspace_id: str,
    candidate_id: str,
    payload: ResumeSkillCandidateDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return confirm_resume_skill_candidate(
            db=db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            candidate_id=candidate_id,
            state=payload.state,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ResumeSkillCandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ResumeSkillCandidateDecisionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@skill_gap_router.post(
    "/workspaces/{workspace_id}/resume-skill-candidates/{candidate_id}/dismiss",
    response_model=ResumeSkillCandidateItem,
)
def dismiss_resume_skill_candidate_route(
    workspace_id: str,
    candidate_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return dismiss_resume_skill_candidate(
            db=db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            candidate_id=candidate_id,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ResumeSkillCandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ResumeSkillCandidateDecisionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@skill_gap_router.delete(
    "/workspaces/{workspace_id}/resume-skill-candidates/{candidate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_resume_skill_candidate_route(
    workspace_id: str,
    candidate_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        delete_resume_skill_candidate(
            db=db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            candidate_id=candidate_id,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ResumeSkillCandidateNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@skill_gap_router.get("/skill-catalog", response_model=SkillCatalogResponse)
def get_skill_catalog_route(
    version: str = Query(default="current"),
    db: Session = Depends(get_db),
):
    try:
        return get_skill_catalog(db, requested_version=version)
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@skill_gap_router.get("/career-roles", response_model=CareerRolesResponse)
def list_career_roles_route(
    version: str = Query(default="current"),
    db: Session = Depends(get_db),
):
    try:
        return list_career_roles(db, requested_version=version)
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@skill_gap_router.get(
    "/career-roles/{role_id}/skills",
    response_model=CareerRoleSkillsResponse,
)
def get_career_role_skills_route(
    role_id: str,
    version: str = Query(default="current"),
    db: Session = Depends(get_db),
):
    try:
        return get_career_role_skills(db, role_id=role_id, requested_version=version)
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CareerRoleNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@skill_gap_router.get(
    "/workspaces/{workspace_id}/career-roles",
    response_model=WorkspaceCareerRolesResponse,
)
def get_workspace_career_roles_route(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_workspace_career_roles(
            db, workspace_id=workspace_id, user_id=current_user.id
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@skill_gap_router.put(
    "/workspaces/{workspace_id}/career-roles",
    response_model=WorkspaceCareerRolesResponse,
)
def replace_workspace_career_roles_route(
    workspace_id: str,
    payload: CareerRoleSelectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return replace_workspace_career_roles(
            db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            role_ids=payload.role_ids,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except InvalidCareerRoleSelectionError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@skill_gap_router.get(
    "/workspaces/{workspace_id}/skills",
    response_model=WorkspaceSkillsResponse,
)
def get_workspace_skills_route(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_workspace_skills(db, workspace_id=workspace_id, user_id=current_user.id)
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@skill_gap_router.put(
    "/workspaces/{workspace_id}/skills/{skill_id}",
    response_model=WorkspaceSkillItem,
)
def set_workspace_skill_state_route(
    workspace_id: str,
    skill_id: str,
    payload: WorkspaceSkillStateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return set_workspace_skill_state(
            db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            skill_id=skill_id,
            state=payload.state,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except SkillNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@skill_gap_router.delete(
    "/workspaces/{workspace_id}/skills/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_workspace_skill_state_route(
    workspace_id: str,
    skill_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        delete_workspace_skill_state(
            db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            skill_id=skill_id,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@skill_gap_router.get(
    "/workspaces/{workspace_id}/skill-gaps",
    response_model=SkillGapResponse,
)
def get_workspace_skill_gap_route(
    workspace_id: str,
    role_id: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_workspace_skill_gap(
            db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            role_id=role_id,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CatalogVersionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except (CareerRoleNotFoundError, CareerRoleNotSelectedError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
