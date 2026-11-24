from sqlalchemy.orm import Session

import models
import schemas
from security import hash_password


# ==================== USERS ====================

def create_user(db: Session, user: schemas.UserCreate):
    db_user = models.User(
        name=user.name,
        email=user.email,
        user_name=user.user_name,
        password=hash_password(user.password),   # נשמר כ-hash, לא כטקסט גלוי
        role=user.role,
        is_active=user.is_active,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_user_name(db: Session, user_name: str):
    return db.query(models.User).filter(models.User.user_name == user_name).first()


def get_users_by_role(db: Session, role: str, skip: int = 0, limit: int = 100):
    return (
        db.query(models.User)
        .filter(models.User.role == role)
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_user(db: Session, user_id: int, user: schemas.UserUpdate):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user is None:
        return None

    # מעדכן רק שדות שנשלחו בפועל
    update_data = user.model_dump(exclude_unset=True)

    # הסיסמה מוצאת מהמילון לפני ה-setattr, אחרת ה-hash נדרס בטקסט גלוי
    new_password = update_data.pop("password", None)
    if new_password:
        update_data["password"] = hash_password(new_password)

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, user_id: int):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user is None:
        return None
    db.delete(db_user)
    db.commit()
    return db_user