# YOURDAO Persona Engine

Local backend for digitizing a person into a structured product/media profile.

The first target case is Mikhail, but the product is generic:

1. Digital profile: who this person is as a system.
2. Ideas and opportunities: what can be extracted from the profile.
3. Concrete offers: what to launch, sell, test, or package.

## Local Run

```bash
cd /Users/kirill/Documents/YOURDAO/yourdao-persona-engine
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8787
```

Open:

```text
http://127.0.0.1:8787/docs
```

## Core Endpoints

- `POST /profiles` - create a person profile.
- `POST /profiles/{profile_id}/sources` - add a source.
- `POST /profiles/{profile_id}/analyze` - run the 100-second style analysis job.
- `GET /jobs/{job_id}` - job state and progress.
- `GET /profiles/{profile_id}/map` - digital profile, opportunities, offers.
- `GET /showcase/mikhail` - waiting-screen content based on Mikhail as the first case.
- `POST /profiles/{profile_id}/onboarding` - save onboarding answers.

## Source Types

- `telegram`
- `instagram`
- `youtube`
- `website`
- `file`
- `manual`

## Secrets

Do not commit secrets. Optional env vars:

- `APIFY_TOKEN`
- `APIFY_INSTAGRAM_ACTOR_ID`
- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`

