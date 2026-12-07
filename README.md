# Email Writer

> Project #48 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

Fill in a recipient, a purpose and a few bullet points, pick a tone, and get a
ready-to-send email. The offline templates are deterministic, so the app works
without an API key. If `OPENAI_API_KEY` is set, the "Use AI" option asks a
compatible chat model to polish the draft.

## Features

- Three tones: `formal`, `friendly`, `concise`
- Bullet points become a clean list
- Subject line generated from the purpose
- Optional sender signature
- JSON API and a browser form with a copy button
- Optional OpenAI-compatible polish, with automatic offline fallback

## Run it

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

```bash
curl -X POST http://127.0.0.1:5000/api/generate \
  -H "Content-Type: application/json" \
  -d "{\"recipient\": \"Jane\", \"purpose\": \"request a project update\", \"tone\": \"formal\", \"bullets\": [\"Current status\", \"Blockers\", \"Next steps\"], \"sender\": \"Manzi\"}"
```

```json
{
  "subject": "Request a project update",
  "body": "Dear Jane,\n\nI am writing to request a project update.\n\n- Current status\n- Blockers\n- Next steps\n\nPlease let me know if you need anything else.\n\nBest regards,\nManzi",
  "tone": "formal",
  "source": "offline"
}
```

## API

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET | `/` | - | Form |
| POST | `/api/generate` | `{recipient, purpose, tone, bullets, sender?, use_ai?}` | `{subject, body, tone, source}` |

`bullets` can be a list or a newline-separated string.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENAI_API_KEY` | unset | Enables `use_ai` |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name |

If the API fails or no key is set, the response still contains the offline
draft and `source` is `offline`.

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `app.py` | Templates, API, optional LLM |
| `test_app.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/email-writer)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t email-writer .
docker run -p 8000:8000 -e PORT=8000 email-writer
```
