
from fastapi import FastAPI
from database import engine, Base
from routers import sections
import models

from routers import courses
from routers import users
from routers import enrollments
from routers import courses, sections, users, enrollments, completed_courses, prerequisites
from routers import courses, sections, users, enrollments, completed_courses
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Course Registration API",
    description="Backend for the Course Registration System",
    version="1.0.0"
)


@app.get("/")
def home():
    return {"message": "Course Registration API is running!"}


app.include_router(courses.router)
app.include_router(sections.router)
app.include_router(users.router)
app.include_router(enrollments.router)
app.include_router(completed_courses.router)
app.include_router(prerequisites.router)