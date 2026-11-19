from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.controllers import student_controller
from app.services.student_service import (
    StudentEmailConflictError,
    StudentNotFoundError,
)

app = FastAPI(title="Python ORM API")
app.include_router(student_controller.router)


@app.exception_handler(StudentNotFoundError)
async def student_not_found_handler(request: Request, exc: StudentNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Student {exc.student_id} not found"},
    )


@app.exception_handler(StudentEmailConflictError)
async def student_email_conflict_handler(
    request: Request, exc: StudentEmailConflictError
):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": f"Email {exc.email} is already registered"},
    )