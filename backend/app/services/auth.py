import hashlib
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Annotated, Protocol

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, ValidationError
from sqlalchemy import select

from app.database.session import build_session_factory
from app.database.models import User as DBUser
from app.config import get_settings


class Role(str, Enum):
    ADMIN = "ADMIN"
    SECURITY_ANALYST = "SECURITY_ANALYST"
    APPROVER = "APPROVER"
    VIEWER = "VIEWER"


class AuthUser(BaseModel):
    user_id: str
    organization_id: str
    role: Role


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return encoded_jwt


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> AuthUser:
    settings = get_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id: str | None = payload.get("sub")
        organization_id: str | None = payload.get("org")
        role_str: str | None = payload.get("role")
        
        if user_id is None or organization_id is None or role_str is None:
            raise credentials_exception
            
        token_data = AuthUser(
            user_id=user_id,
            organization_id=organization_id,
            role=Role(role_str)
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (jwt.InvalidTokenError, ValueError, ValidationError):
        raise credentials_exception
        
    return token_data


class RequireRole:
    def __init__(self, allowed_roles: list[Role]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, user: Annotated[AuthUser, Depends(get_current_user)]) -> AuthUser:
        if user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user


def verify_password(plain_password: str, hashed_password: str) -> bool:
    hasher = hashlib.sha256()
    hasher.update(plain_password.encode("utf-8"))
    return hasher.hexdigest() == hashed_password


def get_password_hash(password: str) -> str:
    hasher = hashlib.sha256()
    hasher.update(password.encode("utf-8"))
    return hasher.hexdigest()


class UserStore(Protocol):
    def authenticate(self, email: str, password: str) -> AuthUser | None: ...


class InMemoryUserStore:
    def __init__(self) -> None:
        self.users = {
            "admin@demo.com": AuthUser(user_id="user-1", organization_id="org-demo", role=Role.ADMIN),
            "analyst@demo.com": AuthUser(user_id="user-2", organization_id="org-demo", role=Role.SECURITY_ANALYST),
            "approver@demo.com": AuthUser(user_id="user-3", organization_id="org-demo", role=Role.APPROVER),
            "viewer@demo.com": AuthUser(user_id="user-4", organization_id="org-demo", role=Role.VIEWER),
            "other@other.com": AuthUser(user_id="user-5", organization_id="org-other", role=Role.ADMIN),
        }
        self.passwords = {email: get_password_hash("password123") for email in self.users}

    def authenticate(self, email: str, password: str) -> AuthUser | None:
        user = self.users.get(email)
        hashed = self.passwords.get(email)
        if user and hashed and verify_password(password, hashed):
            return user
        return None


class PostgresUserStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)

    def authenticate(self, email: str, password: str) -> AuthUser | None:
        with self.session_factory() as session:
            db_user = session.scalar(select(DBUser).where(DBUser.email == email))
            if db_user and db_user.hashed_password and verify_password(password, db_user.hashed_password):
                return AuthUser(
                    user_id=db_user.id,
                    organization_id=db_user.organization_id,
                    role=Role(db_user.role)
                )
            return None


def get_user_store(database_url: str | None = None) -> UserStore:
    settings = get_settings()
    db_url = database_url or settings.database_url
    if db_url.startswith("postgres"):
        return PostgresUserStore(db_url)
    return InMemoryUserStore()

user_store = get_user_store()