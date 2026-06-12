from typing import Annotated

from fastapi import APIRouter, Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import extract_bearer_token, get_mysql_db
from app.core.security import decode_token
from app.models.admin_sum import describe_admin_sums_table
from app.models.teacher_sum import describe_teacher_sums_table
from app.schemas.auth import LoginRequest, LoginToken, RefreshTokenRequest, RegisterRequest, UserInfo
from app.services.auth_service import (
    authenticate_user,
    get_user_from_token,
    issue_tokens,
    refresh_login_tokens,
    register_teacher,
    user_info_from_token_payload,
)
from app.utils.response import api_fail, api_success

router = APIRouter()
security = HTTPBearer(auto_error=False)


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_mysql_db)):
    table_name = "admin_sums" if payload.loginType == "admin" else "teacher_sums"
    try:
        user = authenticate_user(db, payload.userName.strip(), payload.password, payload.loginType)
    except SQLAlchemyError as exc:
        return api_fail(f"数据库连接失败，请检查 MySQL 配置与 {table_name} 表: {exc}", code="5001")

    if user is None:
        role_label = "管理员账号" if payload.loginType == "admin" else "职工号/NetID"
        return api_fail(f"{role_label}或密码错误", code="1001")

    tokens = issue_tokens(user)
    return api_success(LoginToken(**tokens).model_dump())


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_mysql_db)):
    try:
        user, error_msg = register_teacher(
            db,
            payload.employeeId,
            payload.netId,
            payload.teacherName,
            payload.position,
            payload.password,
        )
    except SQLAlchemyError as exc:
        db.rollback()
        return api_fail(f"注册失败，请检查 MySQL 配置与 teacher_sums 表: {exc}", code="5001")

    if error_msg:
        return api_fail(error_msg, code="1002")

    return api_success({"userId": user.user_id, "userName": user.user_name})


@router.get("/getUserInfo")
def get_user_info(
    db: Session = Depends(get_mysql_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
):
    try:
        token = extract_bearer_token(credentials, authorization)
        if not token:
            return api_fail("未登录", code="401")

        payload = decode_token(token)
        if payload.get("type") != "access":
            return api_fail("无效的访问令牌", code="401")

        user = get_user_from_token(db, payload) or user_info_from_token_payload(payload)
        info = UserInfo(
            userId=user.user_id,
            userName=user.user_name,
            roles=user.roles,
            buttons=[],
            userType=user.user_type,
        )
        return api_success(info.model_dump())
    except (InvalidTokenError, ValueError) as exc:
        return api_fail(str(exc), code="401")


@router.post("/refreshToken")
def refresh_token(payload: RefreshTokenRequest):
    try:
        tokens = refresh_login_tokens(payload.refreshToken)
        return api_success(LoginToken(**tokens).model_dump())
    except (InvalidTokenError, ValueError) as exc:
        return api_fail(str(exc), code="401")


@router.get("/teacher-sums/schema")
def get_teacher_sums_schema():
    try:
        columns = describe_teacher_sums_table()
        return api_success({"columns": columns})
    except SQLAlchemyError as exc:
        return api_fail(f"无法读取 teacher_sums 表结构: {exc}", code="5001")


@router.get("/admin-sums/schema")
def get_admin_sums_schema():
    try:
        columns = describe_admin_sums_table()
        return api_success({"columns": columns})
    except SQLAlchemyError as exc:
        return api_fail(f"无法读取 admin_sums 表结构: {exc}", code="5001")
