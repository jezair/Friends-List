import uuid
import aiofiles
from pathlib import Path
from typing import List, Optional

from fastapi import (
    FastAPI, Depends, HTTPException, UploadFile, File, Form, status
)
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import models, schemas
from .models import SessionLocal, create_db_and_tables

# --- SETTINGS ---

MEDIA_DIRECTORY = Path("media")
MEDIA_DIRECTORY.mkdir(parents=True, exist_ok=True)

create_db_and_tables()

app = FastAPI(title="Friend List API")


app.mount(
    f"/{MEDIA_DIRECTORY.name}",
    StaticFiles(directory=MEDIA_DIRECTORY),
    name="media"
)

# ---  Dependencies ---

def get_db():
    """Залежність для отримання сесії БД"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- CRUD  ---

async def save_photo(file: UploadFile) -> str:
    """
    Зберігає завантажений файл у MEDIA_DIRECTORY та повертає URL-шлях
    """
    file_extension = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{file_extension}"
    file_path = MEDIA_DIRECTORY / filename

    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            while content := await file.read(1024 * 1024):
                await out_file.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Не вдалося зберегти файл: {e}"
        )

    return f"/{MEDIA_DIRECTORY.name}/{filename}"

def db_get_friend(db: Session, friend_id: uuid.UUID) -> Optional[models.Friend]:
    """Отримує одного друга за ID."""
    return db.query(models.Friend).filter(models.Friend.id == friend_id).first()

def db_get_friends(db: Session, skip: int = 0, limit: int = 100) -> List[models.Friend]:
    """Отримує список друзів з пагінацією."""
    return db.query(models.Friend).offset(skip).limit(limit).all()

def db_create_friend(
    db: Session,
    name: str,
    profession: str,
    photo_url: str,
    profession_description: Optional[str]
) -> models.Friend:
    """Створює запис про друга в БД."""
    db_friend = models.Friend(
        name=name,
        profession=profession,
        profession_description=profession_description,
        photo_url=photo_url
    )
    db.add(db_friend)
    db.commit()
    db.refresh(db_friend)
    return db_friend

# --- ENDPOINTS ---

@app.post("/friends", response_model=schemas.FriendRead, status_code=status.HTTP_201_CREATED)
async def create_friend(
    name: str = Form(...),
    profession: str = Form(...),
    profession_description: Optional[str] = Form(None),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Створити нового друга. Приймає дані форми та файл.
    """

    photo_url = await save_photo(photo)

    try:
        db_friend = db_create_friend(
            db=db,
            name=name,
            profession=profession,
            photo_url=photo_url,
            profession_description=profession_description
        )
        return db_friend
    except Exception as e:
        (MEDIA_DIRECTORY / Path(photo_url).name).unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Помилка бази даних: {e}"
        )

@app.get("/friends", response_model=List[schemas.FriendRead])
def get_all_friends(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Отримати список всіх друзів
    """
    friends = db_get_friends(db, skip=skip, limit=limit)
    return friends

@app.get("/friends/{id}", response_model=schemas.FriendRead)
def get_one_friend(
    id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """
    Отримати одного друга за його ID
    """
    db_friend = db_get_friend(db, friend_id=id)
    if db_friend is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Друга не знайдено")
    return db_friend

@app.get("/")
def read_root():
    """
    Кореневий ендпоінт з посиланням на документацію
    """
    return {"message": "Вітаємо в API Списку Друзів!", "docs": "/docs"}