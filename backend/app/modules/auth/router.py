from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from app.adapters.auth import DemoIdentityService
from app.core.config import Settings
from app.core.deps import CurrentUser, ServicesDep, SessionDep, UserDep
from app.core.rate_limit import RateLimiter
from app.models import Profile
from app.modules.auth import service
from app.modules.auth.schemas import (
    EmailBody,
    ProfileOut,
    ProfilePatch,
    QuotaOut,
    ResetBody,
    ResetOut,
    SessionOut,
    SignInBody,
    SignUpBody,
)
from app.modules.usage.service import read_quota

router = APIRouter(tags=["account"])


def profile_out(
    session: Session, profile: Profile, user: CurrentUser, settings: Settings
) -> ProfileOut:
    return ProfileOut(
        user_id=user.id,
        email=user.email,
        locale=profile.locale,
        theme=profile.theme,
        consent_at=profile.consent_at,
        demo=settings.is_demo,
        quota=QuotaOut.model_validate(read_quota(session, settings, user.id)),
    )


@router.get("/me")
def read_me(user: UserDep, session: SessionDep, services: ServicesDep) -> ProfileOut:
    return profile_out(session, session.get_one(Profile, user.id), user, services.settings)


@router.patch("/me")
def update_me(
    body: ProfilePatch, user: UserDep, session: SessionDep, services: ServicesDep
) -> ProfileOut:
    profile = service.update_profile(
        session, user.id, locale=body.locale, theme=body.theme, consent=body.consent
    )
    return profile_out(session, profile, user, services.settings)


def build_demo_auth_router(identity: DemoIdentityService) -> APIRouter:
    """Local stand-in for Supabase Auth. No email is sent: reset returns its token directly."""
    demo = APIRouter(prefix="/demo/auth", tags=["demo"])
    by_email = RateLimiter(limit=10, window_seconds=60)
    by_address = RateLimiter(limit=60, window_seconds=60)

    def limit(request: Request, email: str = "") -> None:
        by_address.check(request.client.host if request.client else "unknown")
        if email:
            by_email.check(email.lower())

    @demo.post("/sign-up", status_code=201)
    def sign_up(body: SignUpBody, request: Request) -> SessionOut:
        limit(request, body.email)
        return SessionOut(**vars(identity.sign_up(body.email, body.password)))

    @demo.post("/sign-in")
    def sign_in(body: SignInBody, request: Request) -> SessionOut:
        limit(request, body.email)
        return SessionOut(**vars(identity.sign_in(body.email, body.password)))

    @demo.post("/request-reset")
    def request_reset(body: EmailBody, request: Request) -> ResetOut:
        limit(request, body.email)
        return ResetOut(reset_token=identity.request_reset(body.email))

    @demo.post("/reset", status_code=204)
    def reset(body: ResetBody, request: Request) -> None:
        limit(request)
        identity.reset_password(body.token, body.password)

    return demo
