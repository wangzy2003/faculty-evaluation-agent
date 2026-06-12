from typing import Literal

from pydantic import BaseModel, Field

LoginType = Literal["admin", "user"]


class LoginRequest(BaseModel):
    userName: str = Field(min_length=1, description="登录账号")
    password: str = Field(min_length=1, description="登录密码")
    loginType: LoginType = Field(default="user", description="admin=管理员(admin_sums)，user=教师(teacher_sums)")


class LoginToken(BaseModel):
    token: str
    refreshToken: str


class UserInfo(BaseModel):
    userId: str
    userName: str
    roles: list[str]
    buttons: list[str] = []
    userType: LoginType = "user"


class RefreshTokenRequest(BaseModel):
    refreshToken: str


class RegisterRequest(BaseModel):
    employeeId: str = Field(min_length=1, description="职工号")
    netId: str = Field(min_length=1, description="NetID")
    teacherName: str = Field(min_length=1, description="教师姓名")
    position: str = Field(min_length=1, description="岗位")
    password: str = Field(min_length=6, description="登录密码")
