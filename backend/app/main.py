from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import achievements, ai, auth, health, progress, reminders, task_books, teacher_goals, teachers
from app.core.config import settings


app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(teacher_goals.router, prefix="/api/teacher-goals", tags=["teacher-goals"])
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(teachers.router, prefix="/api/teachers", tags=["teachers"])
app.include_router(progress.router, prefix="/api", tags=["progress"])
app.include_router(task_books.router, prefix="/api/task-books", tags=["task-books"])
app.include_router(achievements.router, prefix="/api/achievements", tags=["achievements"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
app.include_router(reminders.router, prefix="/api/reminders", tags=["reminders"])
