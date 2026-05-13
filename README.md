# Auto-Screening Infrastructure — FactoryAll

Сервис автоматического скрининга производственных компаний.

## Быстрый старт

```bash
# 1. Установка зависимостей
pip install -r requirements.txt

# 2. Настройка окружения
cp config/.env.example config/.env
# Отредактируй config/.env (HH_CLIENT_ID, YOUGILE_TOKEN)

# 3. Запуск скрининга
python -m src.cli screen --industry металлообработка --region "Белгородская область" --output yougile
```

## Архитектура

```
Пользователь (CLI)
  │
  ▼
[Orchestrator] ──► [Rusprofile Parser] ──► [Scorer v1.4] ──► [Filter ≥50] ──► [Yougile]
                   [hh.ru Parser (OAuth)]              └──► [CSV/JSON]
```

## Структура

| Папка | Назначение |
|-------|-----------|
| `config/` | `.env`, `sources.yaml` |
| `src/models/` | Pydantic-модели Lead, RawData |
| `src/parsers/` | Rusprofile, hh.ru |
| `src/scorer/` | ScoringEngine v1.4 + правила по блокам |
| `src/exporters/` | Yougile API, CSV, JSON |
| `src/cli.py` | Точка входа (click) |
| `tests/fixtures/` | HTML/JSON для тестов |

## Статус

| Компонент | Статус |
|-----------|--------|
| Архитектура | ✅ Готово |
| Модели (Pydantic) | ✅ Готово |
| Rusprofile Parser | 🟡 Stub (нужна реализация парсинга) |
| hh.ru Parser | 🔴 Stub (OAuth flow) |
| Scoring Engine | 🟡 Stub (блок A — базовые критерии, остальное — TODO) |
| Yougile Exporter | 🟡 Stub |
| CLI | ✅ Готово (команды screen/test/auth) |

## Документы

- `ARCHITECTURE-v0.1.md` — полная архитектура MVP
- `config/.env.example` — шаблон переменных окружения

---

*FactoryAll. Владимир + Гера.*
