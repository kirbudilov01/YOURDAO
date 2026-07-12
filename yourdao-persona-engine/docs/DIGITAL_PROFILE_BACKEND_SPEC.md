# YOURDAO Persona Engine Spec

## Product idea

YOURDAO Persona Engine turns a person's public and provided materials into three product layers:

1. Digital profile: themes, language, voice, source map, risks, and DAO-style directions.
2. Ideas and opportunities: content, product, service, course, club, and AI workflow options.
3. Concrete offers: what can be tested, sold, or packaged next without sounding like infobusiness.

The first proof case is Mikhail Kosarev. The same structure should later work for any person.

## Source model

Supported source types in the MVP:

- `telegram`: channel/chat export or a reference to a Telegram source.
- `instagram`: Apify-backed public profile/reels/posts parsing.
- `youtube`: channel/video metadata through `yt-dlp` if available.
- `website`: public site text extraction.
- `file`: local files or prepared document/text references.
- `manual`: pasted context, producer notes, onboarding answers.

For the app, these can be shown as a source checklist:

- Telegram
- Instagram
- YouTube
- Website
- Uploaded materials
- Manual notes

## 100-second experience

The backend already exposes a progress job. Frontend can show Mikhail's example while analysis is running:

- Water: depth, meditations, practices, personal philosophy.
- Fire: Shorts, reels, public voice, video, Telegram posts.
- Wood: growth, new branches, course/club/practice library.
- Metal: product form, offer, service, packaging, next action.

Endpoint: `GET /showcase/mikhail`.

## Database entities

- `profiles`: person being digitized.
- `sources`: source containers attached to a profile.
- `source_items`: parsed text/media metadata units.
- `analysis_jobs`: background analysis progress and result.
- `digital_profiles`: latest structured profile result.
- `onboarding_answers`: user confirmation and refinement answers.

## Main API

- `POST /profiles`
- `GET /profiles`
- `POST /profiles/{profile_id}/sources`
- `GET /profiles/{profile_id}/sources`
- `POST /profiles/{profile_id}/analyze`
- `GET /jobs/{job_id}`
- `GET /profiles/{profile_id}/map`
- `POST /profiles/{profile_id}/onboarding`
- `GET /showcase/mikhail`

## Next backend steps

1. Add real upload endpoint for files and archives.
2. Add real Telegram MTProto importer outside repo using private session files.
3. Add transcription queue for voice/video.
4. Add a local LLM/embedding layer for deeper analysis without OpenAI key.
5. Add source confidence and citations per finding.
6. Add product recommendation scoring by audience, trust risk, effort, and revenue potential.
