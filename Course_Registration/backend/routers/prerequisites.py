
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Prerequisite, Course
from schemas import PrerequisiteCreate, PrerequisiteResponse
from auth import require_admin


router = APIRouter(
    prefix="/prerequisites",
    tags=["Prerequisites"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# POST: Add a prerequisite (Admin only)
@router.post(
    "/",
    response_model=PrerequisiteResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)]
)
def create_prerequisite(
        prerequisite: PrerequisiteCreate,
        db: Session = Depends(get_db)
):
    course = db.query(Course).filter(
        Course.id == prerequisite.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    required_course = db.query(Course).filter(
        Course.id == prerequisite.prerequisite_course_id
    ).first()

    if required_course is None:
        raise HTTPException(
            status_code=404,
            detail="Prerequisite course not found"
        )

    if prerequisite.course_id == prerequisite.prerequisite_course_id:
        raise HTTPException(
            status_code=400,
            detail="A course cannot be its own prerequisite"
        )

    existing = db.query(Prerequisite).filter(
        Prerequisite.course_id == prerequisite.course_id,
        Prerequisite.prerequisite_course_id == prerequisite.prerequisite_course_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Prerequisite already exists"
        )

    new_prerequisite = Prerequisite(
        course_id=prerequisite.course_id,
        prerequisite_course_id=prerequisite.prerequisite_course_id
    )

    db.add(new_prerequisite)
    db.commit()
    db.refresh(new_prerequisite)

    return new_prerequisite


# GET: Get all prerequisites
@router.get(
    "/",
    response_model=list[PrerequisiteResponse]
)
def get_prerequisites(db: Session = Depends(get_db)):
    return db.query(Prerequisite).all()


# GET: Get prerequisites for a course
@router.get("/{course_id}")
def get_course_prerequisites(
        course_id: int,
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

    return db.query(Prerequisite).filter(
        Prerequisite.course_id == course_id
    ).all()
