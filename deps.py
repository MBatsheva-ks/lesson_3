from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from database import get_db
import crud
import models
from security import SECRET_KEY, ALGORITHM

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="טוקן לא תקין או שפג תוקפו",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_name: Optional[str] = payload.get("sub")
    if user_name is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="טוקן לא תקין",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = crud.get_user_by_user_name(db, user_name)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="משתמש לא נמצא",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="המשתמש אינו פעיל")
    return user


def ensure_can_write(current_user: models.User = Depends(get_current_user)) -> models.User:
    """מזכיר (secretary) מורשה לקריאה בלבד - חוסם פעולות יצירה, עדכון ומחיקה."""
    if current_user.role == "secretary":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="למזכיר יש הרשאת קריאה בלבד",
        )
    return current_user