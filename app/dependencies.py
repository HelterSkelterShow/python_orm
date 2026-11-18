# app/dependencies.py
from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.repositories.student_repository import StudentRepository
from app.services.student_service import StudentService


def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def get_student_repository(
    session: Session = Depends(get_session),
) -> StudentRepository:
    return StudentRepository(session)


def get_student_service(
    repo: StudentRepository = Depends(get_student_repository),
) -> StudentService:
    return StudentService(repo)