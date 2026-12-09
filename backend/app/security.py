"""Auth helpers: bcrypt hashing + JWT, and RBAC dependencies."""
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import config, models

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALGORITHM = "HS256"
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(user: models.User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRES_HOURS)
    return jwt.encode({"sub": str(user.id), "role": user.role, "exp": exp},
                      config.JWT_SECRET, algorithm=ALGORITHM)


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer),
                     db: Session = Depends(config.get_db)) -> models.User:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not signed in")
    try:
        payload = jwt.decode(creds.credentials, config.JWT_SECRET, algorithms=[ALGORITHM])
        user = db.get(models.User, int(payload["sub"]))
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_role(*roles: str):
    """Dependency factory: only users whose role is in `roles` may call the route."""
    def _check(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail=f"Requires role: {' or '.join(roles)}")
        return user
    return _check


def approved_vendor(user: models.User, db: Session) -> models.Vendor:
    """Return the vendor profile for a vendor user, or 403 if not approved yet."""
    vendor = db.query(models.Vendor).filter_by(user_id=user.id).first()
    if not vendor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No vendor profile")
    if vendor.status != models.VENDOR_APPROVED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"Vendor registration is {vendor.status}; wait for admin approval")
    return vendor
