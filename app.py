from __future__ import annotations

import base64
import re
import shutil
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from openai_codex import ApprovalMode, Codex, Sandbox
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    codex_model: str | None = None
    output_dir: str = "generated"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(title="Codex Image Generation API")
output_root = Path(settings.output_dir).resolve()
output_root.mkdir(parents=True, exist_ok=True)
app.mount("/images/files", StaticFiles(directory=output_root), name="image_files")

SAFE_PART = re.compile(r"^[A-Za-z0-9._-]+$")


class ImageRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    output_dir: str | None = Field(default=None, description="Absolute local directory to save into")
    folder: str | None = Field(default=None, description="Relative folder under OUTPUT_DIR when output_dir is not set")
    filename: str | None = Field(default=None, description="PNG filename, e.g. image.png")
    size: Literal["1024x1024", "1024x1536", "1536x1024", "auto"] = "1024x1024"
    quality: Literal["low", "medium", "high", "auto"] = "auto"
    background: Literal["opaque", "transparent", "auto"] = "auto"


class ImageResponse(BaseModel):
    mime_type: str = "image/png"
    image_base64: str
    job_id: str
    filename: str
    image_path: str
    image_url: str | None = None
    codex_response: str | None = None


class CodexRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


class TextRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


class TextResponse(BaseModel):
    text: str | None
    codex_response: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _safe_output_path(
    job_id: str,
    output_dir: str | None,
    folder: str | None,
    filename: str | None,
) -> tuple[Path, str | None]:
    name = filename or "image.png"
    if not name.endswith(".png") or "/" in name or "\\" in name or not SAFE_PART.match(name):
        raise HTTPException(status_code=400, detail="filename must be a safe .png filename")

    if output_dir:
        directory = Path(output_dir).expanduser()
        if not directory.is_absolute():
            raise HTTPException(status_code=400, detail="output_dir must be an absolute path")
        path = (directory.resolve() / name).resolve()
        relative = (
            str(path.relative_to(output_root))
            if path.is_relative_to(output_root)
            else None
        )
        return path, relative

    parts = [part for part in (folder or job_id).split("/") if part]
    if not parts or any(part in {".", ".."} or not SAFE_PART.match(part) for part in parts):
        raise HTTPException(status_code=400, detail="folder must be a safe relative path")

    path = (output_root.joinpath(*parts) / name).resolve()
    if not path.is_relative_to(output_root):
        raise HTTPException(status_code=400, detail="folder must stay under OUTPUT_DIR")
    return path, "/".join([*parts, name])


@app.post("/images/generate", response_model=ImageResponse)
def generate_image(body: ImageRequest) -> ImageResponse:
    job_id = uuid.uuid4().hex
    image_path, relative_path = _safe_output_path(job_id, body.output_dir, body.folder, body.filename)
    job_dir = (output_root / job_id).resolve()
    staged_path = job_dir / image_path.name
    job_dir.mkdir(parents=True, exist_ok=True)
    image_path.parent.mkdir(parents=True, exist_ok=True)

    prompt = f"""
Create exactly one PNG image at this path:
{staged_path}

Requirements:
- Match this user prompt: {body.prompt}
- Size preference: {body.size}
- Quality preference: {body.quality}
- Background preference: {body.background}
- Write the final PNG to {staged_path.name} only.
- Do not create a web app, do not create documentation, do not ask questions.
- If you need an image generation backend, use the environment and installed Python packages available in this project.
"""

    try:
        with Codex() as codex:
            thread = codex.thread_start(
                cwd=str(job_dir),
                ephemeral=True,
                model=settings.codex_model,
                sandbox=Sandbox.workspace_write,
                approval_mode=ApprovalMode.auto_review,
            )
            result = thread.run(prompt, cwd=str(job_dir), sandbox=Sandbox.workspace_write)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not staged_path.exists():
        raise HTTPException(
            status_code=502,
            detail={
                "message": f"Codex did not create {staged_path.name}",
                "codex_response": result.final_response,
                "job_id": job_id,
            },
        )

    if staged_path != image_path:
        shutil.copyfile(staged_path, image_path)

    image_base64 = base64.b64encode(image_path.read_bytes()).decode()
    return ImageResponse(
        image_base64=image_base64,
        job_id=job_id,
        filename=image_path.name,
        image_path=str(image_path),
        image_url=f"/images/files/{relative_path}" if relative_path else None,
        codex_response=result.final_response,
    )


@app.post("/text/generate", response_model=TextResponse)
def generate_text(body: TextRequest) -> TextResponse:
    try:
        with Codex() as codex:
            thread = codex.thread_start(
                model=settings.codex_model,
                sandbox=Sandbox.workspace_write,
                approval_mode=ApprovalMode.auto_review,
                ephemeral=True,
            )
            result = thread.run(body.prompt, sandbox=Sandbox.workspace_write)
            return TextResponse(text=result.final_response, codex_response=result.final_response)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/codex/run")
def run_codex(body: CodexRequest) -> dict[str, str | None]:
    try:
        with Codex() as codex:
            thread = codex.thread_start(
                model=settings.codex_model,
                sandbox=Sandbox.workspace_write,
                approval_mode=ApprovalMode.auto_review,
            )
            result = thread.run(body.prompt)
            return {"final_response": result.final_response}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
