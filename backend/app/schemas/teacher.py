from pydantic import BaseModel, EmailStr


class TeacherBase(BaseModel):
    name: str
    department: str | None = None
    title: str | None = None
    email: EmailStr | None = None


class TeacherCreate(TeacherBase):
    pass


class TeacherRead(TeacherBase):
    id: int

    model_config = {"from_attributes": True}
