from typing import Optional
from fastapi.responses import JSONResponse
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from security import create_access_token, verify_password
from deps import get_current_user, oauth2_scheme

import crud
import models
import schemas
from database import SessionLocal, engine
import schemas
print("schemas from:", schemas.__file__)
app = FastAPI(title="Task Manager API")


# ==================== תלות: סשן לכל בקשה ====================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== טיפול בשגיאות מסד ====================

@app.exception_handler(IntegrityError)
def integrity_error_handler(request, exc: IntegrityError):
    return JSONResponse(status_code=400, content={"detail": "הפרת אילוץ במסד הנתונים"})


# ==================== USERS ====================

@app.post("/users", response_model=schemas.UserResponse, status_code=201)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, user.email) is not None:
        raise HTTPException(status_code=400, detail="המייל כבר רשום")
    if crud.get_user_by_user_name(db, user.user_name) is not None:
        raise HTTPException(status_code=400, detail="שם המשתמש כבר תפוס")
    return crud.create_user(db, user)


@app.get("/users", response_model=list[schemas.UserResponse])
def read_users(
    role: Optional[str] = None,
    user_name: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # סינון אופציונלי לפי תפקיד: /users?role=qa
    if role is not None:
        if role not in ("developer", "qa", "team_lead"):
            raise HTTPException(status_code=422, detail="תפקיד לא חוקי")
        return crud.get_users_by_role(db, role=role, skip=skip, limit=limit)
    if user_name is not None:
        db_user = crud.get_user_by_user_name(db, user_name)
        return [db_user] if db_user is not None else []
    return crud.get_users(db, skip=skip, limit=limit)

@app.get("/auth/me", response_model=schemas.UserResponse)
def read_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.get("/users/{user_id}", response_model=schemas.UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="משתמש לא נמצא")
    return db_user


@app.put("/users/{user_id}", response_model=schemas.UserResponse)
def update_user(
    user_id: int,
    user: schemas.UserUpdate,
    db: Session = Depends(get_db),
):
    if user.email is not None:
        existing = crud.get_user_by_email(db, user.email)
        if existing is not None and existing.id != user_id:
            raise HTTPException(status_code=400, detail="המייל כבר רשום")
    if user.user_name is not None:
        existing = crud.get_user_by_user_name(db, user.user_name)
        if existing is not None and existing.id != user_id:
            raise HTTPException(status_code=400, detail="שם המשתמש כבר תפוס")
    db_user = crud.update_user(db, user_id=user_id, user=user)
    if db_user is None:
        raise HTTPException(status_code=404, detail="משתמש לא נמצא")
    return db_user


@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    db_user = crud.delete_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="משתמש לא נמצא")
    return None

@app.post("/auth/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = crud.get_user_by_user_name(db, form_data.username)
    if user is None or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="שם משתמש או סיסמה שגויים",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="המשתמש אינו פעיל")

    return {
        "access_token": create_access_token(user.user_name),
        "token_type": "bearer",
    }


@app.post("/auth/login-json", response_model=schemas.Token)
def login_json(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_user_name(db, payload.user_name)
    if user is None or not verify_password(payload.password, user.password):
        raise HTTPException(status_code=401, detail="שם משתמש או סיסמה שגויים")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="המשתמש אינו פעיל")

    return {
        "access_token": create_access_token(user.user_name),
        "token_type": "bearer",
    }



# ==================== PROJECTS ====================

@app.post("/projects", response_model=schemas.ProjectResponse, status_code=201)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    return crud.create_project(db, project)


@app.get("/projects", response_model=list[schemas.ProjectResponse])
def read_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_projects(db, skip=skip, limit=limit)


@app.get("/projects/{project_id}", response_model=schemas.ProjectResponse)
def read_project(project_id: int, db: Session = Depends(get_db)):
    db_project = crud.get_project(db, project_id=project_id)
    if db_project is None:
        raise HTTPException(status_code=404, detail="פרויקט לא נמצא")
    return db_project


# ==================== TASKS ====================

@app.post("/tasks", response_model=schemas.TaskResponse, status_code=201)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    if task.user_id is not None and crud.get_user(db, task.user_id) is None:
        raise HTTPException(status_code=400, detail="user_id לא קיים")
    if task.project_id is not None and crud.get_project(db, task.project_id) is None:
        raise HTTPException(status_code=400, detail="project_id לא קיים")
    return crud.create_task(db, task)


@app.get("/tasks", response_model=list[schemas.TaskResponse])
def read_tasks(
    user_id: Optional[int] = None,
    project_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    # סינון אופציונלי: /tasks?user_id=1&project_id=2
    if user_id is not None:
        return crud.get_tasks_by_user(db, user_id=user_id, skip=skip, limit=limit)
    if project_id is not None:
        return crud.get_tasks_by_project(db, project_id=project_id, skip=skip, limit=limit)
    return crud.get_tasks(db, skip=skip, limit=limit)


@app.get("/tasks/{task_id}", response_model=schemas.TaskResponse)
def read_task(task_id: int, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="משימה לא נמצאה")
    return db_task


@app.put("/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: int, task: schemas.TaskUpdate, db: Session = Depends(get_db)):
    db_task = crud.update_task(db, task_id=task_id, task=task)
    if db_task is None:
        raise HTTPException(status_code=404, detail="משימה לא נמצאה")
    return db_task


