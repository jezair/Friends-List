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

from services import llm

# --- Setup ---

MEDIA_DIRECTORY = Path("media")
MEDIA_DIRECTORY.mkdir(parents=True, exist_ok=True)

create_db_and_tables()

app = FastAPI(title="Friend List API")

app.mount(
    f"/{MEDIA_DIRECTORY.name}",
    StaticFiles(directory=MEDIA_DIRECTORY),
    name="media"
)

# --- Dependencies ---

def get_db():
    """Dependency to get a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- CRUD ---

async def save_photo(file: UploadFile) -> str:
    """
    Saves an uploaded file to MEDIA_DIRECTORY and returns the URL path
    """
    file_extension = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{file_extension}"
    file_path = MEDIA_DIRECTORY / filename

    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            while content := await file.read(1024 * 1024):  # Read 1MB chunks
                await out_file.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {e}"
        )

    return f"/{MEDIA_DIRECTORY.name}/{filename}"

def db_get_friend(db: Session, friend_id: uuid.UUID) -> Optional[models.Friend]:
    """Gets a single friend by ID"""
    return db.query(models.Friend).filter(models.Friend.id == friend_id).first()

def db_get_friends(db: Session, skip: int = 0, limit: int = 100) -> List[models.Friend]:
    """Gets a list of all friends (from all users)"""
    return db.query(models.Friend).offset(skip).limit(limit).all()

# NEW: Get friends for a specific user
def db_get_friends_for_user(db: Session, user_id: int) -> List[models.Friend]:
    """Gets a list of friends filtered by telegram_user_id"""
    return db.query(models.Friend).filter(models.Friend.telegram_user_id == user_id).all()

def db_create_friend(
    db: Session,
    name: str,
    profession: str,
    photo_url: str,
    telegram_user_id: int, # ADDED
    profession_description: Optional[str]
) -> models.Friend:
    """Creates a friend record in the DB"""
    db_friend = models.Friend(
        name=name,
        profession=profession,
        profession_description=profession_description,
        photo_url=photo_url,
        telegram_user_id=telegram_user_id # ADDED
    )
    db.add(db_friend)
    db.commit()
    db.refresh(db_friend)
    return db_friend

# --- Endpoints ---

@app.post("/friends", response_model=schemas.FriendRead, status_code=status.HTTP_201_CREATED)
async def create_friend(
    name: str = Form(...),
    profession: str = Form(...),
    telegram_user_id: int = Form(...), # ADDED
    profession_description: Optional[str] = Form(None),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Create a new friend. Accepts form data and a file
    """
    photo_url = await save_photo(photo)

    try:
        db_friend = db_create_friend(
            db=db,
            name=name,
            profession=profession,
            photo_url=photo_url,
            telegram_user_id=telegram_user_id,
            profession_description=profession_description
        )
        return db_friend
    except Exception as e:
        (MEDIA_DIRECTORY / Path(photo_url).name).unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )

@app.get("/friends", response_model=List[schemas.FriendRead])
def get_all_friends(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get a list of all friends from all users
    """
    friends = db_get_friends(db, skip=skip, limit=limit)
    return friends

@app.get("/users/{telegram_id}/friends", response_model=List[schemas.FriendRead])
def get_friends_for_user(
    telegram_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a list of friends for a specific Telegram user ID
    """
    friends = db_get_friends_for_user(db=db, user_id=telegram_id)
    return friends

@app.get("/friends/{id}", response_model=schemas.FriendRead)
def get_one_friend(
    id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """
    Get a single friend by their ID
    """
    db_friend = db_get_friend(db, friend_id=id)
    if db_friend is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Friend not found")
    return db_friend

@app.post("/friends/{id}/ask", response_model=schemas.AnswerResponse)
async def ask_friend_question(
    id: uuid.UUID,
    request: schemas.QuestionRequest,
    db: Session = Depends(get_db)
):
    """
    Ask questions about your friend's profession via LLM
    """
    db_friend = db_get_friend(db, friend_id=id)
    if db_friend is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No friends found")

    try:
        answer = await llm.generate_answer(
            profession=db_friend.profession,
            description=db_friend.profession_description,
            question=request.question
        )
        return schemas.AnswerResponse(answer=answer)
    except Exception as e:
        print(f"LLM service error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Помилка сервісу ШІ: {e}"
        )

@app.get("/")
def read_root():
    """
    Root endpoint with a link to the API docs
    """
    return {"message": "Welcome to the Friend List API!", "docs": "/docs"}