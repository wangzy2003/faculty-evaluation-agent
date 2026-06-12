from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "HR Secretary Agent"
    app_env: str = "development"
    database_url: str = "sqlite:///./hr_secretary.db"
    upload_dir: str = "uploads"
    backend_cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173",
        validation_alias="BACKEND_CORS_ORIGINS",
    )

    mysql_host: str = Field(default="localhost", validation_alias="MYSQL_HOST")
    mysql_port: int = Field(default=3306, validation_alias="MYSQL_PORT")
    mysql_user: str = Field(default="root", validation_alias="MYSQL_USER")
    mysql_password: str = Field(default="", validation_alias="MYSQL_PASSWORD")
    mysql_database: str = Field(default="tea_goals", validation_alias="MYSQL_DATABASE")
    mysql_table_teacher_sums: str = Field(default="teacher_sums", validation_alias="MYSQL_TABLE_TEACHER_SUMS")
    mysql_table_teacher_goals: str = Field(default="teacher_goals", validation_alias="MYSQL_TABLE_TEACHER_GOALS")

    teacher_goal_employee_id_column: str = Field(default="职工号", validation_alias="TEACHER_GOAL_EMPLOYEE_ID_COLUMN")
    teacher_goal_teacher_name_column: str = Field(default="教师姓名", validation_alias="TEACHER_GOAL_TEACHER_NAME_COLUMN")
    teacher_goal_position_column: str = Field(default="岗位", validation_alias="TEACHER_GOAL_POSITION_COLUMN")
    teacher_goal_assess_start_column: str = Field(default="考核开始时间", validation_alias="TEACHER_GOAL_ASSESS_START_COLUMN")
    teacher_goal_assess_end_column: str = Field(default="考核结束时间", validation_alias="TEACHER_GOAL_ASSESS_END_COLUMN")
    teacher_goal_teaching_column: str = Field(default="教学任务", validation_alias="TEACHER_GOAL_TEACHING_COLUMN")
    teacher_goal_curriculum_column: str = Field(default="课程建设任务", validation_alias="TEACHER_GOAL_CURRICULUM_COLUMN")
    teacher_goal_research_column: str = Field(default="科研任务", validation_alias="TEACHER_GOAL_RESEARCH_COLUMN")
    teacher_goal_other_column: str = Field(default="其他任务", validation_alias="TEACHER_GOAL_OTHER_COLUMN")

    workbuddy_parse_task_book_script: str = Field(
        default=r"C:\Users\Lenovo\.workbuddy\skills\parse-task-book\scripts\parse_task_book.py",
        validation_alias="WORKBUDDY_PARSE_TASK_BOOK_SCRIPT",
    )
    workbuddy_parse_mode: str = Field(default="online", validation_alias="WORKBUDDY_PARSE_MODE")
    workbuddy_api_base_url: str = Field(default="", validation_alias="WORKBUDDY_API_BASE_URL")
    workbuddy_skill_name: str = Field(default="parse-task-book", validation_alias="WORKBUDDY_SKILL_NAME")
    workbuddy_parse_timeout_seconds: int = Field(default=300, validation_alias="WORKBUDDY_PARSE_TIMEOUT_SECONDS")
    workbuddy_parse_fallback_local: bool = Field(default=True, validation_alias="WORKBUDDY_PARSE_FALLBACK_LOCAL")

    auth_username_column: str = Field(default="职工号", validation_alias="AUTH_USERNAME_COLUMN")
    auth_password_column: str = Field(default="password", validation_alias="AUTH_PASSWORD_COLUMN")
    auth_name_column: str = Field(default="教师姓名", validation_alias="AUTH_NAME_COLUMN")
    auth_role_column: str = Field(default="角色", validation_alias="AUTH_ROLE_COLUMN")
    auth_id_column: str = Field(default="", validation_alias="AUTH_ID_COLUMN")
    auth_netid_column: str = Field(default="NetID", validation_alias="AUTH_NETID_COLUMN")

    mysql_table_admin_sums: str = Field(default="admin_sums", validation_alias="MYSQL_TABLE_ADMIN_SUMS")
    auth_admin_username_column: str = Field(default="admin_id", validation_alias="AUTH_ADMIN_USERNAME_COLUMN")
    auth_admin_password_column: str = Field(default="admin_passward", validation_alias="AUTH_ADMIN_PASSWORD_COLUMN")
    auth_admin_id_column: str = Field(default="admin_id", validation_alias="AUTH_ADMIN_ID_COLUMN")

    jwt_secret: str = Field(default="hr-secretary-dev-secret-change-me", validation_alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    jwt_access_expire_minutes: int = Field(default=120, validation_alias="JWT_ACCESS_EXPIRE_MINUTES")
    jwt_refresh_expire_minutes: int = Field(default=10080, validation_alias="JWT_REFRESH_EXPIRE_MINUTES")

    api_success_code: str = Field(default="0000", validation_alias="API_SUCCESS_CODE")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )


settings = Settings()
