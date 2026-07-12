# YOURDAO Night Shift Runbook

## Что работает

Ночная смена работает в `tmux`-сессии `yourdao_services`.

Окна:

- `botapi` - Bot API слой для команд `/tasks`, `/digest`, `/help`.
- `listener` - Telegram user-listener, который читает обычные сообщения AGENTS и кладет идеи в бэклог.
- `night` - автономный ночной воркер, который сам делает продуктово-маркетинговую работу и отчитывается в AGENTS.

## Посмотреть

```bash
tmux attach -t yourdao_services
```

## Логи

```bash
tail -f logs/tmux_bot_api.log
tail -f logs/tmux_user_listener.log
tail -f logs/tmux_night_worker.log
```

## Артефакты ночной смены

```text
reports/night_shift/
```

## Что делает ночной воркер

Он идет фазами:

1. Карта сырья.
2. Продуктовые гипотезы.
3. Банк контент-тем.
4. 7-дневный спринт.
5. Product Desk mini app spec.
6. Утренний отчет.

Каждая фаза пишет файл и отправляет человеческий апдейт в AGENTS.

