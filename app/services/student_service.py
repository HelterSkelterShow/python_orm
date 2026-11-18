# app/services/student_service.py
from sqlalchemy.exc import IntegrityError

from app.models.student import Student
from app.repositories.student_repository import StudentRepository
from app.schemas.student_schema import StudentCreate, StudentPatch, StudentUpdate


class StudentNotFoundError(Exception):
    """Студент с указанным идентификатором не найден."""

    def __init__(self, student_id: int) -> None:
        self.student_id = student_id
        super().__init__(f"Student {student_id} not found")


class StudentEmailConflictError(Exception):
    """Студент с таким email уже существует."""

    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"Email {email} is already registered")


class StudentService:
    """
    Бизнес-логика работы со студентами.

    Отвечает за:
    - оркестрацию вызовов репозитория;
    - бизнес-правила (уникальность email, «не найдено → ошибка»);
    - Unit of Work: commit/rollback на одну бизнес-операцию;
    - трансляцию ошибок в доменное исключение.

    Не знает про HTTP и FastAPI: бросает доменные исключения,
    которые контроллер (или глобальный exception_handler) маппит
    в HTTP-коды.
    """

    def __init__(self, repo: StudentRepository) -> None:
        self.repo = repo

    def list_students(self, with_grades: bool = False) -> list[Student]:
        """Вернуть всех студентов.

        with_grades=True использует selectinload(grades) в репозитории
        и решает проблему N+1, когда оценки действительно нужны.
        Ветвление — это бизнес-решение: клиент сам решает, платить
        ли за загрузку связей.
        """
        if with_grades:
            return self.repo.get_all_with_grades()
        return self.repo.get_all()

    def get_student(self, student_id: int) -> Student:
        """Вернуть студента по id или бросить StudentNotFoundError."""
        student = self.repo.get_by_id(student_id)
        if student is None:
            raise StudentNotFoundError(student_id)
        return student

    def create_student(self, data: StudentCreate) -> Student:
        """
        Создать студента с проверкой уникальности email.
        """
        if self.repo.get_by_email(data.email) is not None:
            raise StudentEmailConflictError(data.email)

        student = Student(name=data.name, email=data.email)
        self.repo.add(student)

        try:
            self.repo.session.commit()
        except IntegrityError:
            self.repo.session.rollback()
            raise StudentEmailConflictError(data.email)

        self.repo.session.refresh(student)
        return student

    def update_student(self, student_id: int, data: StudentUpdate) -> Student:
        """
        Полное обновление студента (семантика PUT).
        """
        student = self.get_student(student_id)  # бросит NotFound, если нет

        if data.email != student.email:
            existing = self.repo.get_by_email(data.email)
            if existing is not None and existing.id != student_id:
                raise StudentEmailConflictError(data.email)

        student.name = data.name
        student.email = data.email

        try:
            self.repo.session.commit()
        except IntegrityError:
            self.repo.session.rollback()
            raise StudentEmailConflictError(data.email)

        self.repo.session.refresh(student)
        return student

    def patch_student(self, student_id: int, data: StudentPatch) -> Student:
        """
        Частичное обновление (семантика PATCH).
        """
        student = self.get_student(student_id)

        if data.name is not None:
            student.name = data.name

        if data.email is not None and data.email != student.email:
            existing = self.repo.get_by_email(data.email)
            if existing is not None and existing.id != student_id:
                raise StudentEmailConflictError(data.email)
            student.email = data.email

        try:
            self.repo.session.commit()
        except IntegrityError:
            self.repo.session.rollback()
            if data.email is not None:
                raise StudentEmailConflictError(data.email)
            raise

        self.repo.session.refresh(student)
        return student

    def delete_student(self, student_id: int) -> None:
        """
        Удалить студента по id.
        """
        student = self.get_student(student_id)
        self.repo.delete(student)
        self.repo.session.commit()