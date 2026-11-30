from sqlalchemy import create_engine, text
from datetime import date
from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


engine = create_engine(DATABASE_URL)



class Base(DeclarativeBase):
    pass

class SessionRow(Base):
    __tablename__ = "sessions"          # the existing table's name

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date]
    duration_min: Mapped[int | None]    
    location: Mapped[str | None]

    climbs: Mapped[list["ClimbRow"]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)
    
class ClimbRow(Base):
    __tablename__ = "climbs"            # the existing table's name

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id"))
    style: Mapped[str]
    grade: Mapped[str]
    attempts: Mapped[int]
    sent: Mapped[bool]

    session: Mapped["SessionRow"] = relationship(back_populates="climbs")
def get_db():
    with Session(engine) as session:
        yield session