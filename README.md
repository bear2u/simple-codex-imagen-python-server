# Python Codex Image Generation API

FastAPI server that asks the `openai-codex` Python SDK to create `image.png`, then returns it as base64.

## Run

```bash
cp .env.example .env
uv sync
uv run uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Codex auth is reused by `openai-codex`; run its login flow first if the API returns an auth error.

## Generate Image

```bash
curl -X POST http://localhost:8010/images/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt":"A clean product photo of a glass keyboard on a white desk",
    "folder":"products",
    "filename":"keyboard.png"
  }'
```

Save to an absolute local directory instead:

```bash
curl -X POST http://localhost:8010/images/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt":"A clean product photo of a glass keyboard on a white desk",
    "output_dir":"/absolute/path/to/output",
    "filename":"keyboard.png"
  }'
```

The response is PNG base64 plus the saved file path and URL:

```json
{
  "mime_type": "image/png",
  "image_base64": "...",
  "job_id": "...",
  "filename": "keyboard.png",
  "image_path": ".../generated/products/keyboard.png",
  "image_url": "/images/files/products/keyboard.png",
  "codex_response": "..."
}
```

`image_url` is only set for files saved under the server `OUTPUT_DIR`. Absolute local paths outside that directory return `image_url: null`.

When running with Docker Compose, `${HOME}:${HOME}` is mounted so absolute `output_dir` values under your home directory can be written from inside the container.

Swagger UI: `http://localhost:8010/docs`

## Codex imagegen Skill

This repo includes a Codex skill that makes `imagegen` use this local API instead of the built-in image tool:

```bash
mkdir -p ~/.codex/skills/imagegen
cp skills/imagegen/SKILL.md ~/.codex/skills/imagegen/SKILL.md
```

After installing it, image generation requests should call:

```bash
curl -fsS http://localhost:8010/images/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt": "A clean square test image with the text IMAGEGEN TEST",
    "output_dir": "/absolute/path/to/output",
    "filename": "imagegen-test.png",
    "size": "1024x1024",
    "quality": "low",
    "background": "opaque"
  }'
```

The API first creates the image in its mounted `OUTPUT_DIR`, then copies it to `output_dir` when an absolute destination is requested. The skill still verifies that `image_path` exists after generation.

## Codex SDK Endpoint

## Generate Text

```bash
curl -X POST http://localhost:8010/text/generate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"사과 이미지를 설명해줘"}'
```

Response:

```json
{
  "text": "...",
  "codex_response": "..."
}
```

```bash
curl -X POST http://localhost:8000/codex/run \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Explain this repository in three bullets."}'
```

This is the raw Codex SDK passthrough endpoint.
