
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import SessionLocal
from models import CompletedCourse, User, Course
from schemas import CompletedCourseCreate, CompletedCourseResponse
from auth import get_current_user, require_admin


router = APIRouter(
    prefix="/completed-courses",
    tags=["Completed Courses"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# POST: Add a completed course (Admin only)
@router.post(
    "/",
    response_model=CompletedCourseResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)]
)
def add_completed_course(
        completed: CompletedCourseCreate,
        db: Session = Depends(get_db)
):
    student = db.query(User).filter(
        User.id == completed.student_id,
        User.role == "student",
        User.is_active == True
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Active student not found"
        )

    course = db.query(Course).filter(
        Course.id == completed.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    existing = db.query(CompletedCourse).filter(
        CompletedCourse.student_id == completed.student_id,
        CompletedCourse.course_id == completed.course_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Course already marked as completed"
        )

    new_completed = CompletedCourse(
        student_id=completed.student_id,
        course_id=completed.course_id,
        grade=completed.grade
    )

    db.add(new_completed)
    db.commit()
    db.refresh(new_completed)

    return new_completed


# GET: Get all completed courses (Admin only)
@router.get(
    "/",
    response_model=list[CompletedCourseResponse],
    dependencies=[Depends(require_admin)]
)
def get_completed_courses(db: Session = Depends(get_db)):
    return db.query(CompletedCourse).all()


# GET: Get completed courses for one student
# Student can view their own courses. Admin can view any student.
@router.get(
    "/student/{student_id}",
    response_model=list[CompletedCourseResponse]
)
def get_student_completed_courses(
        student_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if (
            current_user.role != "admin"
            and current_user.id != student_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only view your own completed courses"
        )

    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student"
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return db.query(CompletedCourse).filter(
        CompletedCourse.student_id == student_id
    ).all()
