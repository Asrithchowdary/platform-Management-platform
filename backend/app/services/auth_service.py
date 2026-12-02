from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories import tokens as token_repo
from app.repositories import users as user_repo
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserOut


def register_user(db: Session, payload: RegisterRequest) -> User:
    email = payload.email.lower()
    if user_repo.get_by_email(db, email):
        raise ConflictError("An account with this email already exists")
    if user_repo.get_by_username(db, payload.username):
        raise ConflictError("This username is already taken")

    user = User(
        username=payload.username,
        email=email,
        hashed_password=hash_password(payload.password),
    )
    try:
        return user_repo.create(db, user)
    except IntegrityError:
        db.rollback()
        raise ConflictError("The email or username is already in use")


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = user_repo.get_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("This account is inactive")
    return user


def build_token_response(user: User) -> TokenResponse:
    token, _, _ = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def logout(db: Session, claims: dict) -> None:
    jti = claims.get("jti")
    if not jti:
        return
    expires_at = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)
    token_repo.revoke(db, jti, expires_at)
