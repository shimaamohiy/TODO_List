
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Enrollment, User, Section, Course, Prerequisite, CompletedCourse
from schemas import EnrollmentCreate, EnrollmentResponse
from auth import get_current_user, require_admin


router = APIRouter(
    prefix="/enrollments",
    tags=["Enrollments"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Check schedule conflicts
def has_schedule_conflict(db, student_id, new_section):
    student_enrollments = db.query(Enrollment).filter(
        Enrollment.student_id == student_id,
        Enrollment.status == "enrolled"
    ).all()

    for enrollment in student_enrollments:
        old_section = db.query(Section).filter(
            Section.id == enrollment.section_id
        ).first()

        if old_section is None:
            continue

        new_days = set(
            day.strip().lower()
            for day in new_section.days.split(",")
        )

        old_days = set(
            day.strip().lower()
            for day in old_section.days.split(",")
        )

        if not new_days.intersection(old_days):
            continue

        if (
                new_section.start_time < old_section.end_time
                and new_section.end_time > old_section.start_time
        ):
            return True

    return False


# Check missing prerequisites
def has_missing_prerequisites(db, student_id, section):
    prerequisites = db.query(Prerequisite).filter(
        Prerequisite.course_id == section.course_id
    ).all()

    for prerequisite in prerequisites:
        completed = db.query(CompletedCourse).filter(
            CompletedCourse.student_id == student_id,
            CompletedCourse.course_id == prerequisite.prerequisite_course_id
        ).first()

        if completed is None:
            required_course = db.query(Course).filter(
                Course.id == prerequisite.prerequisite_course_id
            ).first()

            course_name = (
                required_course.course_code
                if required_course else "Unknown"
            )

            return course_name

    return None


# Check maximum credit hours
MAX_CREDIT_HOURS = 18


def has_credit_hours_limit_exceeded(db, student_id, new_section):
    current_credit_hours = db.query(Course.credit_hours).join(
        Section, Course.id == Section.course_id
    ).join(
        Enrollment, Section.id == Enrollment.section_id
    ).filter(
        Enrollment.student_id == student_id,
        Enrollment.status == "enrolled"
    ).all()

    total_hours = sum(hours[0] for hours in current_credit_hours)

    new_course = db.query(Course).filter(
        Course.id == new_section.course_id
    ).first()

    if new_course is None:
        return True

    total_hours += new_course.credit_hours

    return total_hours > MAX_CREDIT_HOURS


# POST: Register student in a section
# Student can register themselves only. Admin can register any student.
@router.post(
    "/",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_enrollment(
        enrollment: EnrollmentCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if (
            current_user.role == "student"
            and current_user.id != enrollment.student_id
    ):
        raise HTTPException(
            status_code=403,
            detail="Students can only enroll themselves"
        )

    if current_user.role not in ["student", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Not authorized"
        )

    # Check student
    student = db.query(User).filter(
        User.id == enrollment.student_id,
        User.role == "student",
        User.is_active == True
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Active student not found"
        )

    # Check section
    section = db.query(Section).filter(
        Section.id == enrollment.section_id
    ).first()

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Section not found"
        )

    # Check old enrollment
    existing = db.query(Enrollment).filter(
        Enrollment.student_id == enrollment.student_id,
        Enrollment.section_id == enrollment.section_id
    ).first()

    if existing and existing.status == "enrolled":
        raise HTTPException(
            status_code=409,
            detail="Student already enrolled in this section"
        )

    # Check schedule conflict
    if has_schedule_conflict(db, enrollment.student_id, section):
        raise HTTPException(
            status_code=400,
            detail="Schedule conflict: student already has another section at this time"
        )

    # Check prerequisites
    missing_prerequisite = has_missing_prerequisites(
        db,
        enrollment.student_id,
        section
    )

    if missing_prerequisite:
        raise HTTPException(
            status_code=400,
            detail=f"Prerequisite not completed: {missing_prerequisite}"
        )

    # Check maximum credit hours
    if has_credit_hours_limit_exceeded(
            db,
            enrollment.student_id,
            section
    ):
        raise HTTPException(
            status_code=400,
            detail="Maximum credit hours limit exceeded (18 hours)"
        )

    # Check capacity
    enrolled_count = db.query(Enrollment).filter(
        Enrollment.section_id == enrollment.section_id,
        Enrollment.status == "enrolled"
    ).count()

    if enrolled_count >= section.capacity:
        raise HTTPException(
            status_code=400,
            detail="Section is full"
        )

    # Reactivate old enrollment
    if existing and existing.status == "dropped":
        existing.status = "enrolled"
        db.commit()
        db.refresh(existing)
        return existing

    # Create new enrollment
    new_enrollment = Enrollment(
        student_id=enrollment.student_id,
        section_id=enrollment.section_id,
        status="enrolled"
    )

    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)

    return new_enrollment


# GET: Get all enrollments (Admin only)
@router.get(
    "/",
    response_model=list[EnrollmentResponse],
    dependencies=[Depends(require_admin)]
)
def get_enrollments(db: Session = Depends(get_db)):
    return db.query(Enrollment).all()


# GET: Get enrollments for one student
# Student can view their own enrollments. Admin can view any student.
@router.get(
    "/student/{student_id}",
    response_model=list[EnrollmentResponse]
)
def get_student_enrollments(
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
            detail="You can only view your own enrollments"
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

    return db.query(Enrollment).filter(
        Enrollment.student_id == student_id,
        Enrollment.status == "enrolled"
    ).all()


# DELETE: Drop enrollment
# Student can drop their own enrollment. Admin can drop any enrollment.
@router.delete("/{enrollment_id}")
def drop_enrollment(
        enrollment_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    enrollment = db.query(Enrollment).filter(
        Enrollment.id == enrollment_id
    ).first()

    if enrollment is None:
        raise HTTPException(
            status_code=404,
            detail="Enrollment not found"
        )

    if (
            current_user.role != "admin"
            and current_user.id != enrollment.student_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only drop your own enrollment"
        )

    if enrollment.status == "dropped":
        raise HTTPException(
            status_code=400,
            detail="Enrollment is already dropped"
        )

    enrollment.status = "dropped"
    db.commit()

    return {"message": "Enrollment dropped successfully"}
