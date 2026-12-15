
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Course
from schemas import CourseCreate, CourseResponse

from fastapi import HTTPException
from auth import require_admin
router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# GET: Get all courses
@router.get("/", response_model=list[CourseResponse])
def get_courses(db: Session = Depends(get_db)):
    return db.query(Course).all()


# POST: Add a new course
@router.post(
    "/",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)]
)
def create_course(
        course: CourseCreate,
        db: Session = Depends(get_db)
):
    new_course = Course(
        course_code=course.course_code,
        course_name=course.course_name,
        credit_hours=course.credit_hours,
        description=course.description
    )

    db.add(new_course)
    db.commit()
    db.refresh(new_course)

    return new_course
# GET: Get one course
@router.get("/{course_id}", response_model=CourseResponse)
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    return course


# PUT: Update course
@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
        course_id: int,
        updated_data: CourseCreate,
        db: Session = Depends(get_db)
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    course.course_code = updated_data.course_code
    course.course_name = updated_data.course_name
    course.credit_hours = updated_data.credit_hours
    course.description = updated_data.description

    db.commit()
    db.refresh(course)

    return course


# DELETE: Delete course
@router.delete("/{course_id}")
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    db.delete(course)
    db.commit()

    return {"message": "Course deleted successfully"}
