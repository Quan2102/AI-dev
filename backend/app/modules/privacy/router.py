from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.deps import ServicesDep, SessionDep, UserDep
from app.modules.privacy import service

router = APIRouter(tags=["account"])


@router.get("/me/export")
def export_me(user: UserDep, session: SessionDep) -> JSONResponse:
    return JSONResponse(
        service.export_data(session, user),
        headers={"Content-Disposition": 'attachment; filename="studyflow-export.json"'},
    )


@router.delete("/me", status_code=204)
def delete_me(user: UserDep, services: ServicesDep) -> None:
    service.delete_account(services, user.id)
