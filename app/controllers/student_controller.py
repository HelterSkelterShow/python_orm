# app/controllers/student_controller.py
from fastapi import APIRouter, Depends, Query, status

from app.dependencies import get_student_service
from app.schemas.student_schema import (
    StudentCreate,
    StudentPatch,
    StudentResponse,
    StudentUpdate,
    StudentWithGradesResponse,
)
from app.services.student_service import StudentService

router = APIRouter(prefix="/students", tags=["students"])


@router.get(
    "/",
    response_model=list[StudentWithGradesResponse],
    summary="Список студентов",
)
def list_students(
    with_grades: bool = Query(
        default=False,
        description="Загрузить оценки вместе со студентами (selectinload, решает N+1)",
    ),
    service: StudentService = Depends(get_student_service),
):
    """Вернуть всех студентов.

    При with_grades=true оценки загружаются одним дополнительным
    запросом (selectinload) — это дешевле, чем N+1 запросов
    при ленивой загрузке. При with_grades=false связи не трогаются.
    """
    return service.list_students(with_grades=with_grades)


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Студент по id",
)
def get_student(
    student_id: int,
    service: StudentService = Depends(get_student_service),
):
    """Вернуть студента по id. Если нет — 404 (через глобальный handler)."""
    return service.get_student(student_id)


@router.post(
    "/",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать студента",
)
def create_student(
    payload: StudentCreate,
    service: StudentService = Depends(get_student_service),
):
    """Создать студента.

    Валидация формата (email, длина) — на Pydantic (422 при ошибке).
    Уникальность email проверяет сервис (409 при конфликте через
    глобальный handler StudentEmailConflictError).
    """
    return service.create_student(payload)


@router.put(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Полностью обновить студента",
)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    service: StudentService = Depends(get_student_service),
):
    """Полное обновление (PUT): оба поля обязательны.

    404 — если студента нет; 409 — если новый email занят другим.
    """
    return service.update_student(student_id, payload)


@router.patch(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Частично обновить студента",
)
def patch_student(
    student_id: int,
    payload: StudentPatch,
    service: StudentService = Depends(get_student_service),
):
    """Частичное обновление (PATCH): меняются только переданные поля.

    Поле, отсутствующее в теле (None), не трогается. 404 — если
    студента нет; 409 — если новый email занят другим.
    """
    return service.patch_student(student_id, payload)


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить студента",
)
def delete_student(
    student_id: int,
    service: StudentService = Depends(get_student_service),
) -> None:
    """Удалить студента. Оценки удаляются каскадно.

    404 — если студента нет (DELETE несуществующего ресурса — это
    ошибка, а не «тихий успех»).
    """
    service.delete_student(student_id)