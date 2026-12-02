from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.token import RevokedToken


def is_revoked(db: Session, jti: str) -> bool:
    return db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti)) is not None


def revoke(db: Session, jti: str, expires_at) -> None:
    if is_revoked(db, jti):
        return
    db.add(RevokedToken(jti=jti, expires_at=expires_at))
    db.commit()
