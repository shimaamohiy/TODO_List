
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Section, Course
from schemas import SectionCreate, SectionResponse
from auth import require_admin


router = APIRouter(
    prefix="/sections",
    tags=["Sections"]
)


# Database connection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# GET: Get all sections
@router.get("/", response_model=list[SectionResponse])
def get_sections(db: Session = Depends(get_db)):
    return db.query(Section).all()


# POST: Create a new section (Admin only)
@router.post(
    "/",
    response_model=SectionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)]
)
def create_section(
        section: SectionCreate,
        db: Session = Depends(get_db)
):
    course = db.query(Course).filter(
        Course.id == section.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    new_section = Section(**section.model_dump())

    db.add(new_section)
    db.commit()
    db.refresh(new_section)

    return new_section


# GET: Get one section by ID
@router.get("/{section_id}", response_model=SectionResponse)
def get_section(
        section_id: int,
        db: Session = Depends(get_db)
):
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Section not found"
        )

    return section


# PUT: Update a section (Admin only)
@router.put(
    "/{section_id}",
    response_model=SectionResponse,
    dependencies=[Depends(require_admin)]
)
def update_section(
        section_id: int,
        updated_data: SectionCreate,
        db: Session = Depends(get_db)
):
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Section not found"
        )

    course = db.query(Course).filter(
        Course.id == updated_data.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    section.course_id = updated_data.course_id
    section.section_number = updated_data.section_number
    section.instructor_name = updated_data.instructor_name
    section.days = updated_data.days
    section.start_time = updated_data.start_time
    section.end_time = updated_data.end_time
    section.capacity = updated_data.capacity
    section.room = updated_data.room

    db.commit()
    db.refresh(section)

    return section


# DELETE: Delete a section (Admin only)
@router.delete(
    "/{section_id}",
    dependencies=[Depends(require_admin)]
)
def delete_section(
        section_id: int,
        db: Session = Depends(get_db)
):
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Section not found"
        )

    db.delete(section)
    db.commit()

    return {"message": "Section deleted successfully"}
