from typing import Optional
from fastapi.responses import JSONResponse
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm

from security import create_access_token, verify_password
from deps import get_current_user, ensure_can_write
import crud
import models
import schemas
from database import get_db

app = FastAPI(title="Task Manager API")


# ==================== טיפול בשגיאות מסד ====================

@app.exception_handler(IntegrityError)
def integrity_error_handler(request, exc: IntegrityError):
    return JSONResponse(status_code=400, content={"detail": "הפרת אילוץ במסד הנתונים"})


# ==================== AUTH ====================

@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, user.email) is not None:
        raise HTTPException(status_code=400, detail="המייל כבר רשום")
    if crud.get_user_by_user_name(db, user.user_name) is not None:
        raise HTTPException(status_code=400, detail="שם המשתמש כבר תפוס")
    return crud.create_user(db, user)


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


@app.get("/auth/me", response_model=schemas.UserResponse)
def read_me(current_user: models.User = Depends(get_current_user)):
    return current_user


# ==================== USERS ====================

@app.post("/users", response_model=schemas.UserResponse, status_code=201)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    return register(user, db)


@app.get("/users", response_model=list[schemas.UserResponse])
def read_users(
    role: Optional[str] = None,
    user_name: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # משתמש רגיל רואה רק את עצמו
    if current_user.role == "user":
        return [current_user]

    # מנהל ומזכיר רואים את כולם
    if role is not None:
        if role not in ("admin", "secretary", "user"):
            raise HTTPException(status_code=422, detail="תפקיד לא חוקי")
        return crud.get_users_by_role(db, role=role, skip=skip, limit=limit)
    if user_name is not None:
        db_user = crud.get_user_by_user_name(db, user_name)
        return [db_user] if db_user is not None else []
    return crud.get_users(db, skip=skip, limit=limit)


@app.get("/users/{user_id}", response_model=schemas.UserResponse)
def read_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.role == "user" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="אין הרשאה לצפות בנתוני משתמש אחר")
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="משתמש לא נמצא")
    return db_user


@app.put("/users/{user_id}", response_model=schemas.UserResponse)
def update_user(
    user_id: int,
    user: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    if current_user.role == "user" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="אין הרשאה לעדכן משתמש אחר")
    if current_user.role != "admin" and user.role is not None:
        raise HTTPException(status_code=403, detail="רק מנהל יכול לשנות תפקיד משתמש")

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
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="אין הרשאה למחוק משתמש אחר")
    db_user = crud.delete_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="משתמש לא נמצא")
    return None


# ==================== PROJECTS ====================

@app.post("/projects", response_model=schemas.ProjectResponse, status_code=201)
def create_project(
    project: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    owner_id = project.owner_id if (current_user.role == "admin" and project.owner_id) else current_user.id
    if crud.get_user(db, owner_id) is None:
        raise HTTPException(status_code=400, detail="owner_id לא קיים")
    return crud.create_project(db, project, owner_id=owner_id)


@app.get("/projects", response_model=list[schemas.ProjectResponse])
def read_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.role == "user":
        return crud.get_projects_by_owner(db, owner_id=current_user.id, skip=skip, limit=limit)
    return crud.get_projects(db, skip=skip, limit=limit)


@app.get("/projects/{project_id}", response_model=schemas.ProjectResponse)
def read_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    db_project = crud.get_project(db, project_id=project_id)
    if db_project is None:
        raise HTTPException(status_code=404, detail="פרויקט לא נמצא")
    if current_user.role == "user" and db_project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לצפות בפרויקט של משתמש אחר")
    return db_project


@app.put("/projects/{project_id}", response_model=schemas.ProjectResponse)
def update_project(
    project_id: int,
    project: schemas.ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    db_project = crud.get_project(db, project_id=project_id)
    if db_project is None:
        raise HTTPException(status_code=404, detail="פרויקט לא נמצא")
    if current_user.role == "user" and db_project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לעדכן פרויקט של משתמש אחר")
    return crud.update_project(db, project_id=project_id, project=project)


@app.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    db_project = crud.get_project(db, project_id=project_id)
    if db_project is None:
        raise HTTPException(status_code=404, detail="פרויקט לא נמצא")
    if current_user.role == "user" and db_project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה למחוק פרויקט של משתמש אחר")
    crud.delete_project(db, project_id=project_id)
    return None


# ==================== TASKS ====================

@app.post("/tasks", response_model=schemas.TaskResponse, status_code=201)
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    project = crud.get_project(db, task.project_id)
    if project is None:
        raise HTTPException(status_code=400, detail="project_id לא קיים")
    if current_user.role == "user" and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה להוסיף משימה לפרויקט של משתמש אחר")

    target_user_id = task.user_id if (current_user.role == "admin" and task.user_id) else current_user.id
    if crud.get_user(db, target_user_id) is None:
        raise HTTPException(status_code=400, detail="user_id לא קיים")
    return crud.create_task(db, task, user_id=target_user_id)


@app.get("/tasks", response_model=list[schemas.TaskResponse])
def read_tasks(
    user_id: Optional[int] = None,
    project_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # משתמש רגיל מקבל רק משימות שלו
    if current_user.role == "user":
        tasks = crud.get_tasks_by_user(db, user_id=current_user.id, skip=skip, limit=limit)
        if project_id is not None:
            return [t for t in tasks if t.project_id == project_id]
        return tasks

    # מנהל ומזכיר רואים הכל ויכולים לסנן
    if user_id is not None:
        return crud.get_tasks_by_user(db, user_id=user_id, skip=skip, limit=limit)
    if project_id is not None:
        return crud.get_tasks_by_project(db, project_id=project_id, skip=skip, limit=limit)
    return crud.get_tasks(db, skip=skip, limit=limit)


@app.get("/tasks/{task_id}", response_model=schemas.TaskResponse)
def read_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="משימה לא נמצאה")
    if current_user.role == "user" and db_task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לצפות במשימה של משתמש אחר")
    return db_task


@app.put("/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(
    task_id: int,
    task: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="משימה לא נמצאה")
    if current_user.role == "user" and db_task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה לעדכן משימה של משתמש אחר")
    return crud.update_task(db, task_id=task_id, task=task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(ensure_can_write),
):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="משימה לא נמצאה")
    if current_user.role == "user" and db_task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="אין הרשאה למחוק משימה של משתמש אחר")
    crud.delete_task(db, task_id=task_id)
    return None