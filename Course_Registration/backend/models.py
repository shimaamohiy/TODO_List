
from sqlalchemy import (Column, Integer, String, Boolean, ForeignKey , UniqueConstraint, DateTime, func
)
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="student", nullable=False)
    is_active = Column(Boolean, default=True)


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    course_code = Column(String(20), unique=True, nullable=False)
    course_name = Column(String(100), nullable=False)
    credit_hours = Column(Integer, nullable=False)
    description = Column(String(500), nullable=True)


class Section(Base):
    __tablename__ = "sections"

    id = Column(Integer, primary_key=True, index=True)

    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)

    section_number = Column(String(20), nullable=False)
    instructor_name = Column(String(100), nullable=False)

    days = Column(String(50), nullable=False)
    start_time = Column(String(10), nullable=False)
    end_time = Column(String(10), nullable=False)

    capacity = Column(Integer, nullable=False)
    room = Column(String(50), nullable=True)

class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    section_id = Column(
        Integer,
        ForeignKey("sections.id"),
        nullable=False
    )

    status = Column(String(20), default="enrolled", nullable=False)

    enrolled_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "section_id",
            name="unique_student_section"
        ),
    )


class Prerequisite(Base):
    __tablename__ = "prerequisites"

    id = Column(Integer, primary_key=True, index=True)

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    prerequisite_course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "course_id",
            "prerequisite_course_id",
            name="unique_prerequisite"
        ),
    )

class CompletedCourse(Base):
    __tablename__ = "completed_courses"

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    grade = Column(String(5), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "course_id",
            name="unique_student_completed_course"
        ),
    )
