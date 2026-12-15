
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


# User Schemas

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=8)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


# Course Schemas

class CourseCreate(BaseModel):
    course_code: str
    course_name: str
    credit_hours: int = Field(gt=0)
    description: Optional[str] = None


class CourseResponse(BaseModel):
    id: int
    course_code: str
    course_name: str
    credit_hours: int
    description: Optional[str] = None

    model_config = {"from_attributes": True}


# Section Schemas

class SectionCreate(BaseModel):
    course_id: int
    section_number: str
    instructor_name: str
    days: str
    start_time: str
    end_time: str
    capacity: int = Field(gt=0)
    room: Optional[str] = None


class SectionResponse(BaseModel):
    id: int
    course_id: int
    section_number: str
    instructor_name: str
    days: str
    start_time: str
    end_time: str
    capacity: int
    room: Optional[str] = None

    model_config = {"from_attributes": True}

# Enrollment Schemas

class EnrollmentCreate(BaseModel):
    student_id: int
    section_id: int


class EnrollmentResponse(BaseModel):
    id: int
    student_id: int
    section_id: int
    status: str

    model_config = {"from_attributes": True}

class CompletedCourseCreate(BaseModel):
    student_id: int
    course_id: int
    grade: Optional[str] = None


class CompletedCourseResponse(BaseModel):
    id: int
    student_id: int
    course_id: int
    grade: Optional[str] = None

    model_config = {"from_attributes": True}
class PrerequisiteCreate(BaseModel):
    course_id: int
    prerequisite_course_id: int


class PrerequisiteResponse(BaseModel):
    id: int
    course_id: int
    prerequisite_course_id: int

    model_config = {"from_attributes": True}
class LoginRequest(BaseModel):
        email: EmailStr
        password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"