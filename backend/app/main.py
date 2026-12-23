from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Request, Query
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from app.config import settings
from app.database import Base, engine, get_db
from app.models import User, Project, Episode, Asset, ActivityLog, RevokedToken
from app.schemas import RegisterIn, LoginIn, TokenOut, UserOut, ProjectIn, ProjectOut, EpisodeIn, EpisodeOut, SettingsUpdate, ProjectUpdate
from app.security import hash_password, verify_password, create_token, decode_token

app = FastAPI(title="AI Animation Production Company API", version="0.1.0")
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
bearer = HTTPBearer(auto_error=False)
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".glb", ".gltf", ".pdf", ".txt", ".json"}

@app.on_event("startup")
def startup():
    if settings.app_env.lower() != "production":
        Base.metadata.create_all(bind=engine)

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = decode_token(credentials.credentials)
        revoked = db.get(RevokedToken, payload["jti"])
        if revoked:
            expiry = revoked.expires_at
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if expiry > datetime.now(timezone.utc):
                raise HTTPException(status_code=401, detail="Token has been revoked")
        user = db.get(User, payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Inactive or unknown user")
    return user

def owned_project(db: Session, project_id: str, user_id: str) -> Project:
    project = db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user_id))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@app.get("/api/v1/health")
def health(): return {"status": "ok", "service": "api"}

@app.get("/api/v1/ready")
def ready(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ready"}

@app.post("/api/v1/auth/register", response_model=TokenOut, status_code=201)
@limiter.limit("5/minute")
def register(request: Request, data: RegisterIn, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=email, full_name=data.full_name.strip(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit(); db.refresh(user)
    except IntegrityError:
        db.rollback(); raise HTTPException(status_code=409, detail="Email already registered")
    return {"access_token": create_token(user.id), "user": user}

@app.post("/api/v1/auth/login", response_model=TokenOut)
@limiter.limit("10/minute")
def login(request: Request, data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active: raise HTTPException(status_code=403, detail="Account is inactive")
    return {"access_token": create_token(user.id), "user": user}

@app.get("/api/v1/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)): return user

@app.get("/api/v1/projects", response_model=list[ProjectOut])
def list_projects(q: str | None = None, status: str | None = None, project_type: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db), user: User = Depends(current_user)):
    statement = select(Project).where(Project.owner_id == user.id)
    if q:
        statement = statement.where(Project.name.ilike(f"%{q[:120]}%"))
    if status:
        statement = statement.where(Project.status == status)
    if project_type:
        statement = statement.where(Project.project_type == project_type)
    return list(db.scalars(statement.order_by(Project.created_at.desc()).limit(limit).offset(offset)).all())

@app.post("/api/v1/projects", response_model=ProjectOut, status_code=201)
def create_project(data: ProjectIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    project = Project(owner_id=user.id, **data.model_dump()); db.add(project); db.add(ActivityLog(user_id=user.id, event="project.created", detail=data.name)); db.commit(); db.refresh(project); return project

@app.get("/api/v1/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return owned_project(db, project_id, user.id)

@app.patch("/api/v1/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, data: ProjectUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    project = owned_project(db, project_id, user.id)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one project field must be supplied")
    for key, value in changes.items(): setattr(project, key, value)
    db.add(ActivityLog(user_id=user.id, event="project.updated", detail=project.name))
    db.commit(); db.refresh(project); return project

@app.delete("/api/v1/projects/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    project = owned_project(db, project_id, user.id)
    files = [Path(settings.storage_root).resolve() / a.storage_key for a in db.scalars(select(Asset).where(Asset.project_id == project_id, Asset.owner_id == user.id)).all()]
    db.add(ActivityLog(user_id=user.id, event="project.deleted", detail=project.name)); db.delete(project); db.commit()
    for path in files: path.unlink(missing_ok=True)
    return None

@app.get("/api/v1/projects/{project_id}/episodes", response_model=list[EpisodeOut])
def list_episodes(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    owned_project(db, project_id, user.id)
    return list(db.scalars(select(Episode).where(Episode.project_id == project_id).order_by(Episode.episode_number)).all())

@app.post("/api/v1/projects/{project_id}/episodes", response_model=EpisodeOut, status_code=201)
def create_episode(project_id: str, data: EpisodeIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    owned_project(db, project_id, user.id)
    episode = Episode(project_id=project_id, **data.model_dump()); db.add(episode)
    db.add(ActivityLog(user_id=user.id, event="episode.created", detail=data.title))
    try: db.commit(); db.refresh(episode)
    except IntegrityError: db.rollback(); raise HTTPException(status_code=409, detail="Episode number already exists")
    return episode

@app.post("/api/v1/projects/{project_id}/assets", status_code=201)
async def upload_asset(project_id: str, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(current_user)):
    owned_project(db, project_id, user.id)
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS: raise HTTPException(status_code=415, detail="Unsupported file extension")
    content = await file.read(settings.max_upload_bytes + 1)
    if not content or len(content) > settings.max_upload_bytes: raise HTTPException(status_code=413, detail="Empty or oversized file")
    signatures = {
        ".png": content.startswith(bytes.fromhex("89504e470d0a1a0a")),
        ".jpg": content.startswith(bytes.fromhex("ffd8ff")),
        ".jpeg": content.startswith(bytes.fromhex("ffd8ff")),
        ".webp": len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP",
        ".pdf": content.startswith(b"%PDF-"),
    }
    if suffix in signatures and not signatures[suffix]:
        raise HTTPException(status_code=415, detail="File signature does not match its extension")
    if suffix == ".glb":
        if len(content) < 12 or content[:4] != b"glTF" or int.from_bytes(content[4:8], "little") != 2 or int.from_bytes(content[8:12], "little") != len(content):
            raise HTTPException(status_code=415, detail="Invalid GLB header or declared length")
    if suffix in {".json", ".gltf"}:
        try:
            parsed = json.loads(content.decode("utf-8"))
            if suffix == ".gltf" and not isinstance(parsed, dict):
                raise ValueError("glTF root must be an object")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raise HTTPException(status_code=415, detail="Invalid JSON or glTF document")
    if suffix == ".txt":
        try: content.decode("utf-8")
        except UnicodeDecodeError: raise HTTPException(status_code=415, detail="Text file must be UTF-8")
    key = uuid4().hex + suffix
    root = Path(settings.storage_root).resolve(); root.mkdir(parents=True, exist_ok=True)
    target = (root / key).resolve()
    if root not in target.parents: raise HTTPException(status_code=400, detail="Invalid storage path")
    target.write_bytes(content)
    asset = Asset(owner_id=user.id, project_id=project_id, filename=Path(file.filename or "upload").name[:255], storage_key=key, mime_type={".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".glb":"model/gltf-binary",".gltf":"model/gltf+json",".pdf":"application/pdf",".txt":"text/plain",".json":"application/json"}[suffix], size_bytes=len(content))
    db.add(asset)
    try: db.commit(); db.refresh(asset)
    except Exception:
        db.rollback(); target.unlink(missing_ok=True); raise
    return {"id": asset.id, "filename": asset.filename, "size_bytes": asset.size_bytes}

@app.get("/api/v1/dashboard/summary")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    projects = list(db.scalars(select(Project).where(Project.owner_id == user.id)).all())
    return {"total_projects": len(projects), "planning": sum(p.status == "planning" for p in projects), "in_production": sum(p.status == "in_production" for p in projects)}


@app.get("/api/v1/projects/{project_id}/assets")
def list_assets(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    owned_project(db, project_id, user.id)
    rows = db.scalars(select(Asset).where(Asset.project_id == project_id, Asset.owner_id == user.id).order_by(Asset.created_at.desc())).all()
    return [{"id": a.id, "filename": a.filename, "mime_type": a.mime_type, "size_bytes": a.size_bytes, "created_at": a.created_at} for a in rows]

@app.get("/api/v1/assets")
def list_user_assets(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.execute(
        select(Asset, Project.name)
        .join(Project, Asset.project_id == Project.id)
        .where(Asset.owner_id == user.id, Project.owner_id == user.id)
        .order_by(Asset.created_at.desc())
        .limit(limit).offset(offset)
    ).all()
    return [{"id": asset.id, "project_id": asset.project_id, "project_name": project_name, "filename": asset.filename, "mime_type": asset.mime_type, "size_bytes": asset.size_bytes, "created_at": asset.created_at} for asset, project_name in rows]

@app.get("/api/v1/assets/{asset_id}/download")
def download_asset(asset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.owner_id == user.id))
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    path = (Path(settings.storage_root).resolve() / asset.storage_key).resolve()
    root = Path(settings.storage_root).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Asset file not found")
    return FileResponse(path, media_type=asset.mime_type, filename=asset.filename)

@app.delete("/api/v1/assets/{asset_id}", status_code=204)
def delete_asset(asset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.owner_id == user.id))
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    path = (Path(settings.storage_root).resolve() / asset.storage_key).resolve()
    db.delete(asset)
    db.commit()
    if Path(settings.storage_root).resolve() in path.parents:
        path.unlink(missing_ok=True)
    return None

@app.get("/api/v1/activity")
def recent_activity(limit: int = 20, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 100")
    rows = db.scalars(select(ActivityLog).where(ActivityLog.user_id == user.id).order_by(ActivityLog.created_at.desc()).limit(limit)).all()
    return [{"id": row.id, "event": row.event, "detail": row.detail, "created_at": row.created_at} for row in rows]


@app.post("/api/v1/auth/logout", status_code=204)
def logout(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db), user: User = Depends(current_user)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = decode_token(credentials.credentials)
        expiry = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        if not db.get(RevokedToken, payload["jti"]):
            db.add(RevokedToken(jti=payload["jti"], expires_at=expiry))
            db.commit()
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=401, detail="Invalid token")
    return None


@app.get("/api/v1/settings")
def get_settings(user: User = Depends(current_user)):
    return {"theme_preference": user.theme_preference, "default_pipeline": user.default_pipeline}

@app.patch("/api/v1/settings")
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    user.theme_preference = data.theme_preference
    user.default_pipeline = data.default_pipeline
    db.add(ActivityLog(user_id=user.id, event="settings.updated", detail="Studio preferences updated"))
    db.commit()
    return {"theme_preference": user.theme_preference, "default_pipeline": user.default_pipeline}


@app.patch("/api/v1/episodes/{episode_id}", response_model=EpisodeOut)
def update_episode(episode_id: str, data: EpisodeIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    episode = db.scalar(select(Episode).join(Project).where(Episode.id == episode_id, Project.owner_id == user.id))
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    episode.episode_number = data.episode_number
    episode.title = data.title
    try:
        db.commit()
        db.refresh(episode)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Episode number already exists")
    return episode

@app.delete("/api/v1/episodes/{episode_id}", status_code=204)
def delete_episode(episode_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    episode = db.scalar(select(Episode).join(Project).where(Episode.id == episode_id, Project.owner_id == user.id))
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    db.add(ActivityLog(user_id=user.id, event="episode.deleted", detail=episode.title))
    db.delete(episode)
    db.commit()
    return None
