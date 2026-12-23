from pydantic import BaseModel, ConfigDict, EmailStr, Field

class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=128)
class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    model_config = ConfigDict(from_attributes=True)
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=5000)
    project_type: str = Field(default="anime_3d", pattern="^(anime_3d|cinematic|hybrid)$")
class ProjectOut(ProjectIn):
    id: str
    status: str
    model_config = ConfigDict(from_attributes=True)
class EpisodeIn(BaseModel):
    episode_number: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=160)
class EpisodeOut(EpisodeIn):
    id: str
    status: str
    model_config = ConfigDict(from_attributes=True)


class SettingsUpdate(BaseModel):
    theme_preference: str = Field(default="dark", pattern="^(dark|light)$")
    default_pipeline: str = Field(default="anime_3d", pattern="^(anime_3d|cinematic|hybrid)$")


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=5000)
    project_type: str | None = Field(default=None, pattern="^(anime_3d|cinematic|hybrid)$")
    status: str | None = Field(default=None, pattern="^(planning|in_production|on_hold|completed|archived)$")
