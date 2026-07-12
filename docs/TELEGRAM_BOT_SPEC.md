# #YOURDAO Telegram Bot Spec

The bot is the communication layer for YOURDAO operations.

## Rules

- Every report to AGENTS starts with `#YOURDAO`.
- The bot should write calmly, practically, and in plain human Russian.
- The bot should explain what happened, why it matters for YOURDAO, and what opportunity or next step it creates.
- The bot should avoid internal technical labels in user-facing reports unless they are truly useful.
- The bot should not use hype, fake urgency, income promises, or guru-style language.
- The bot should treat voice notes as first-class input and transcribe them locally when possible.
- The bot should turn useful chat input into a local task backlog.
- Bot credentials must stay outside the repository.

Private env path:

`/Users/kirill/Documents/Codex/.codex-private/yourdao/telegram-bot.env`

Required variables:

- `YOURDAO_BOT_TOKEN`
- `YOURDAO_AGENTS_CHAT_ID`
- `YOURDAO_BOT_HASHTAG`

Optional variables:

- `YOURDAO_WHISPER_MODEL`, defaults to `base`
- `YOURDAO_TASKS_DIR`, defaults to `/Users/kirill/Documents/YOURDAO/tasks`

Voice transcription should work through the local `whisper` command. No OpenAI API key is required.

## Local Work Output

- `tasks/yourdao_tasks.jsonl` stores every captured task as structured JSON lines.
- `tasks/YOURDAO_BACKLOG.md` is the human-readable working backlog.

## Commands

- `/tasks` or `/backlog` shows recent open tasks.
- `/digest` or `/status` shows a short backlog summary.
- `/help` shows what the bot can do.

## Input Types

- Text message
- Link
- Voice note
- Audio file
- Document

## Classification Tags

- `content`
- `product`
- `market`
- `lead`
- `question`
- `idea`
- `feedback`
- `ops`

## Report Format

```text
#YOURDAO

Поймал голосовое/аудио: продуктовая идея.

Что там по сути:
...

Что это значит для нас:
...

Что можно сделать дальше:
...
```

## Daily Digest Format

```text
#YOURDAO Daily Digest

1. New insights
- ...

2. Content candidates
- ...

3. Product signals
- ...

4. Questions for Mikhail
- ...

5. Next actions
- ...
```
