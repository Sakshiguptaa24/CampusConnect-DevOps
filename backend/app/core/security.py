from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    secret_key = settings.get_validated_secret_key()
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    try:
        secret_key = settings.get_validated_secret_key()
        payload = jwt.decode(token, secret_key, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    from app.models.user import User

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )
    return user


async def get_current_admin(current_user=Depends(get_current_user)):
    """Kept for backward compatibility with existing admin routes."""
    if not (current_user.is_admin or current_user.role in ["super_admin", "institution_admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Administrator access required.",
        )
    return current_user


async def require_super_admin(current_user=Depends(get_current_user)):
    """Platform Super Admin access only."""
    if current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform Super Administrator privileges required.",
        )
    return current_user


async def require_institution_admin(current_user=Depends(get_current_user)):
    """Institution Admin or Platform Super Admin access."""
    if current_user.role not in ["super_admin", "institution_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institution Administrator privileges required.",
        )
    return current_user


async def require_faculty_or_admin(current_user=Depends(get_current_user)):
    """Faculty, Institution Admin, or Platform Super Admin."""
    if current_user.role not in ["super_admin", "institution_admin", "faculty"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faculty or Administrator privileges required.",
        )
    return current_user


async def require_club_admin(current_user=Depends(get_current_user)):
    """Club Admin, Institution Admin, or Super Admin."""
    if current_user.role not in ["super_admin", "institution_admin", "club_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Club Administrator or higher privileges required.",
        )
    return current_user


def get_tenant_context(request: Request, current_user=Depends(get_current_user)) -> int:
    """
    Enforces strict tenant boundaries.
    Non-super-admins cannot access data for an institution they do not belong to.
    """
    header_tenant = request.headers.get("X-Tenant-ID") or request.headers.get("X-Institution-ID")
    query_tenant = request.query_params.get("institution_id")
    target_tenant_str = header_tenant or query_tenant

    target_tenant_id = None
    if target_tenant_str:
        try:
            target_tenant_id = int(target_tenant_str)
        except ValueError:
            target_tenant_id = None

    # Super admin can switch tenant context
    if current_user.role == "super_admin":
        return target_tenant_id or current_user.institution_id or 1

    # Standard users: verify they belong to target_tenant_id
    user_tenant_id = current_user.institution_id or 1

    if target_tenant_id and target_tenant_id != user_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant access forbidden. You cannot access resources outside your assigned institution.",
        )

    return user_tenant_id
