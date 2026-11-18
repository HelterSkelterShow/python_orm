# app/schemas/student_schema.py
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Grade (только для вложенного вывода) ----------

class GradeResponse(BaseModel):
    """Оценка в ответе API (вложена в StudentWithGradesResponse).

    Поля повторяют ORM-модель Grade. Поле student умышленно
    отсутствует — иначе при сериализации вложенных grades Pydantic
    ушёл бы в рекурсию Student.grades → Grade.student → Student.grades → ...
    """
    id: int
    course: str
    score: int
    student_id: int

    model_config = ConfigDict(from_attributes=True)


# ---------- Student ----------

class StudentBase(BaseModel):
    """Поля студента, общие для входа и выхода.

    Ограничения выведены из ORM-модели Student:
    - name: String(100)          → max_length=100
    - email: String(200), unique → max_length=200 + проверка
      уникальности в сервисе (Pydantic про БД не знает)
    EmailStr дополнительно проверяет формат email до обращения
    к БД, чтобы клиент получал 422, а не IntegrityError.
    """
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=200)


class StudentCreate(StudentBase):
    """Данные для создания студента (POST /students/).

    Совпадает с StudentBase: все поля обязательны. Отдельный класс
    нужен, чтобы сигнатура эндпоинта говорила «это create» и чтобы
    позже можно было добавить поля только для создания (например,
    пароль или флаг согласия), не задевая update.
    """
    pass


class StudentUpdate(StudentBase):
    """Данные для полного обновления студента (PUT /students/{id}).

    Семантика PUT: клиент присылает полное новое состояние,
    поэтому оба поля обязательны. Для частичного обновления
    используется StudentPatch.
    """
    pass


class StudentPatch(BaseModel):
    """Данные для частичного обновления (PATCH /students/{id}).

    Все поля Optional со значением None: это единственный способ
    отличить «поле не передано» (не трогать) от «передано»
    (обновить). Сервис меняет только те поля, что не None.
    Ограничения те же, что в StudentBase — выведены из String(100)
    и String(200).
    """
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = Field(default=None, max_length=200)


class StudentResponse(StudentBase):
    """Базовое представление студента в ответах API — без связей.

    Используется в POST, PUT, PATCH и GET /students/{id}.
    Содержит id (из primary_key) и не содержит grades:
    - selectinload(grades) дороже простого get по id;
    - клиент получает ровно объявленные поля, без «утечки»
      внутренних атрибутов ORM-модели.

    from_attributes=True разрешает Pydantic читать поля
    ORM-объекта Student через getattr, а не только из dict.
    """
    id: int

    model_config = ConfigDict(from_attributes=True)


class StudentWithGradesResponse(StudentResponse):
    """Студент с вложенными оценками (GET /students/?with_grades=true).

    Наследует id/name/email от StudentResponse и добавляет grades,
    каждый элемент которого валидируется через GradeResponse.
    from_attributes унаследован, поэтому Pydantic прочитает
    student.grades (список ORM-объектов Grade) и рекурсивно
    провалидирует каждый элемент.

    default_factory=list, а не = [] — защита от изменяемого
    значения по умолчанию (каждый экземпляр получит свой список).
    """
    grades: list[GradeResponse] = Field(default_factory=list)