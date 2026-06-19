---
name: "imagegen"
description: "Generate raster images through the local python-codex-image-gen Docker service at http://localhost:8010. Use when Codex should create a bitmap asset such as a photo, illustration, UI mockup, product image, thumbnail, transparent PNG, or visual variant."
---

# Image Generation Skill

Generate images through the local Docker service, not the built-in `image_gen` tool.

## Default Mode

Use the local `python-codex-image-gen` HTTP API:

```bash
curl -fsS http://localhost:8010/health
```

```bash
curl -fsS http://localhost:8010/images/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt": "<final prompt>",
    "output_dir": "<absolute output directory>",
    "filename": "<descriptive-name>.png",
    "size": "1024x1024",
    "quality": "auto",
    "background": "auto"
  }'
```

API fields:
- `prompt`: final image prompt, required.
- `output_dir`: absolute local directory to save into. Prefer this for project assets.
- `folder`: relative folder under the service default output directory. Use only for throwaway output.
- `filename`: PNG filename, for example `hero-v2.png`.
- `size`: `1024x1024`, `1024x1536`, `1536x1024`, or `auto`.
- `quality`: `low`, `medium`, `high`, or `auto`.
- `background`: `opaque`, `transparent`, or `auto`.

The response includes `image_path`, `filename`, `job_id`, `image_base64`, and optional `image_url`.
After every request, verify that `image_path` exists. If it does not, decode `image_base64` to the intended output file.

## Rules

- Use `POST http://localhost:8010/images/generate` by default for generation.
- Do not call the built-in `image_gen` tool unless this local service is down and the user agrees to the fallback.
- For transparent images, set `"background": "transparent"` and save as PNG.
- For batches or variants, make one HTTP request per distinct asset. Do not invent a batch layer.
- If the API fails, show the HTTP error/status briefly and stop; do not silently switch providers.
- If the API succeeds but does not write the file, save `image_base64` yourself to the chosen filename.
- Do not edit the system skill or legacy `scripts/image_gen.py` for normal work.

## Save Policy

- If the user names a destination, use it.
- If the image is for the current project, save inside the workspace with `output_dir`.
- If it is preview-only, save under `<workspace>/tmp/imagegen/`.
- Never leave a project-referenced asset only in the service default output directory.
- Do not overwrite existing files unless explicitly requested. Use a versioned sibling such as `hero-v2.png`.

## Workflow

1. Decide intent: new image, variant, or edit-like regeneration.
2. Pick output path and filename before generating.
3. Shape the prompt only as much as needed.
4. Health-check the service if availability is uncertain.
5. Call `/images/generate`.
6. Verify `image_path` exists; if missing, decode `image_base64` into the intended file path.
7. Inspect or verify the saved output when quality, text, transparency, or layout matters.
8. Report the saved path, final prompt, and that local Docker HTTP mode was used.

## Edit Limits

This local endpoint generates images. It does not expose masked or exact file-preserving image editing.

- If an edit can be restated as a regenerated image, use the local API.
- If exact preservation, masks, or pixel-level editing are required, explain the limit and ask before using another tool.
- For local reference images, inspect them with `view_image` first when visual preservation matters.

## Prompt Guidance

Use a compact spec. Omit fields that do not help.

```text
Use case: <photo | product | UI mockup | infographic | ad | logo | illustration | concept>
Asset type: <where it will be used>
Primary request: <user request>
Subject: <main subject>
Scene/backdrop: <environment>
Style/medium: <photo/illustration/3D/etc>
Composition/framing: <wide/close/top-down; placement>
Lighting/mood: <lighting + mood>
Text (verbatim): "<exact text>"
Constraints: <must keep/must avoid>
Avoid: no watermark, no unwanted text
```

For transparent PNGs:

```text
Create the requested subject as a transparent-background PNG.
Keep the subject fully separated from the transparent background with crisp edges and generous padding.
No cast shadow, no contact shadow, no reflection, no watermark, and no text unless explicitly requested.
```

Prompt rules:
- Preserve specific user prompts; do not add arbitrary characters, brands, slogans, palettes, or story beats.
- For generic prompts, add only practical composition and polish details.
- Quote exact text and require verbatim rendering when text appears in the image.
- Use `quality: low` for drafts, `auto` or `high` for finals.
- Use `1024x1024` for square, `1536x1024` for landscape, `1024x1536` for portrait.
