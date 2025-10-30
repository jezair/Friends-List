import uuid
from sqlalchemy import create_engine, Column, String, BigInteger
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.types import UUID as SQLAlchemyUUID

SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class Friend(Base):
    __tablename__ = "friends"

    id = Column(SQLAlchemyUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    profession = Column(String, nullable=False)
    profession_description = Column(String, nullable=True)

    telegram_user_id = Column(BigInteger, index=True, nullable=False)

    photo_url = Column(String, nullable=False)

def create_db_and_tables():
    Base.metadata.create_all(bind=engine)