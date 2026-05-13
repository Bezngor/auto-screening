---
format_version: "1.0"
project: "01-auto-screening"
type: "architecture"
version: "v0.1"
status: "draft"
---

# Архитектура Auto-Screening MVP v0.1

## Цель
Сервис автоматического скрининга производственных компаний. На вход — отрасль/регион. На выход — оценённые лиды (0–100 баллов), прошедшие порог, в виде задач Yougile.

---

## Принцип
**Pipeline:** Источники → Парсеры → Скорер → Экспортёр → Yougile

```
Пользователь (CLI)
  │
  ▼
[Input] Отрасль + Регион + (опционально: список ИНН)
  │
  ▼
┌─────────────┐
│ Orchestrator │ ← Запускает парсеры, собирает результаты
└─────────────┘
  │
  ├─► [Rusprofile Parser] ──► RawData
  │      (Поиск по отрасли/региону)
  │
  └─► [hh.ru Parser] ───────► RawData
         (OAuth API, если employer_id известен)
  │
  ▼
[Scoring Engine v1.4] ← Алгоритм баллов 0–100
  │
  ▼
[Filter] Порог: ≥50 баллов
  │
  ├─► PASS → [Yougile Connector] → Задача в Yougile
  └─► FAIL → [CSV/JSON Export] → Архив
```

---

## Источники данных (MVP v0.1)

| Источник | Приоритет | Статус | Данные |
|----------|-----------|--------|--------|
| **Rusprofile** | P1 | ✅ Работает без авторизации | ОКВЭД, ОГРН, дата рег., руководитель, часть финансов |
| **hh.ru** | P2 | 🟡 Требует OAuth-приложение | Вакансии, ротация, инструменты |

**Исключено из MVP:** СБИС (платный), Контур (платный), LinkedIn (блокировка РФ), Telegram (ручной), Yandex Maps (нет данных по производству).

---

## Технический стек

| Компонент | Технология | Обоснование |
|-----------|-----------|-------------|
| Язык | Python 3.11+ | Простота, библиотеки парсинга, скорость разработки |
| HTTP | `requests` + `urllib3` | Простой синхронный парсинг |
| HTML-парсинг | `BeautifulSoup4` + `lxml` | Rusprofile — статический HTML |
| API (hh.ru) | `httpx` (async) | OAuth + async для rate limits |
| Модели | `pydantic` | Валидация, сериализация, JSON Schema |
| CLI | `click` | Стандарт для Python CLI |
| Конфиг | `python-dotenv` + YAML | `.env` для секретов, `.yaml` для настроек |
| Логирование | `structlog` | Структурированные логи для отладки |

**Почему не Node.js/Go:**
- Node.js: хорош для frontend, но синхронный парсинг менее удобен (async/await головная боль для новичков)
- Go: быстрый, но boilerplate для HTTP-парсинга огромный, медленнее разрабатывать MVP
- Python: оптимальный баланс скорости разработки и готовых библиотек для наших задач

---

## Модульная структура

```
auto-screening/
├── config/
│   ├── .env.example              ← Шаблон: HH_CLIENT_ID, HH_CLIENT_SECRET, YOUGILE_TOKEN
│   ├── sources.yaml              ← URL, timeouts, retries по источникам
│   └── scoring.yaml              ← Веса баллов по блокам A–F
├── src/
│   ├── __init__.py
│   ├── models/
│   │   └── lead.py               ← Pydantic: Lead, RawData, ScoredLead
│   ├── parsers/
│   │   ├── base.py               ← BaseParser (интерфейс)
│   │   ├── rusprofile.py         ← RusprofileParser
│   │   └── hhru.py               ← HhRuParser (OAuth + API)
│   ├── scorer/
│   │   ├── engine.py             ← ScoringEngine: calculate(raw_data) → score
│   │   └── rules/                ← Правила по блокам
│   │       ├── block_a.py        ← Базовые критерии (ОКВЭД, численность, возраст)
│   │       ├── block_b.py        ← Боли (вакансии, ротация)
│   │       ├── block_c.py        ← Попытки внедрения
│   │       ├── block_d.py        ← Конкуренты / альтернативы
│   │       ├── block_e.py        ← Рост / падение
│   │       └── block_f.py        ← Риски / юридические
│   ├── exporters/
│   │   ├── base.py
│   │   ├── json_exporter.py      ← JSON/CSV для локального хранения
│   │   ├── csv_exporter.py
│   │   └── yougile.py            ← YougileAPI: create_task(scored_lead)
│   └── cli.py                    ← Точка входа
│       └── commands:
│           ├── screen.py         ← `auto-screen screen --industry X --region Y`
│           ├── test.py           ← `auto-screen test --source rusprofile`
│           └── auth.py           ← `auto-screen auth hhru` (OAuth flow)
├── tests/
│   ├── fixtures/
│   │   ├── rusprofile_zavod_metalpress.html  ← Сохранённая страница
│   │   └── hhru_vacancies.json               ← Мок API-ответ
│   ├── test_parser_rusprofile.py
│   └── test_scorer.py
├── requirements.txt
└── README.md
```

---

## JSON Schema: Lead (унифицированный формат)

```json
{
  "lead_id": "uuid",
  "source": "rusprofile|hh.ru|manual",
  "inn": "7450078779",
  "name": "ООО Завод Металлпресс",
  "region": "г. Белгород",
  "industry_okved": "25.11",
  "industry_name": "Производство строительных металлических конструкций",
  "raw_data": {
    "from_rusprofile": { ... },
    "from_hhru": { ... }
  },
  "score": 67,
  "score_breakdown": {
    "block_a": 15,
    "block_b": 22,
    "block_c": 8,
    "block_d": 5,
    "block_e": 12,
    "block_f": 5
  },
  "passed": true,
  "created_at": "2026-05-13T10:00:00Z"
}
```

---

## Порог и фильтрация

| Параметр | Значение |
|----------|----------|
| Минимальный балл для PASS | **50** |
| Максимальный балл | 100 |
| Обязательные pass/fail | Блок A (базовые критерии) — ВСЕ должны быть ✅ |

Логика:
1. Блок A проверяет базовые критерии (производство, 30–200 чел., Россия, >3 лет). Если хоть один FAIL — лид отбраковывается независимо от баллов.
2. Если блок A пройден — считаем сумму баллов B–F.
3. Если сумма ≥50 — PASS → Yougile.
4. Если <50 — FAIL → экспорт в CSV (для анализа, почему не прошёл).

---

## Контракты между модулями

| Модуль → Модуль | Данные | Тип |
|-----------------|--------|-----|
| `Parser` → `Orchestrator` | `List[RawData]` | Сырые данные из источника |
| `Orchestrator` → `Scorer` | `List[RawData]` | Агрегированные данные по компании |
| `Scorer` → `Filter` | `ScoredLead` | Оценённый лид с разбивкой |
| `Filter` → `YougileExporter` | `ScoredLead` (score ≥50) | Прошедшие порог |
| `Filter` → `CsvExporter` | `ScoredLead` (score <50) | Непрошедшие |

---

## CLI-команды (ручной запуск)

```bash
# Основная команда: скрининг по отрасли + региону
python -m auto_screening screen \
  --industry "металлообработка" \
  --region "Белгородская область" \
  --output yougile \
  --threshold 50

# Тест одного источника
python -m auto_screening test --source rusprofile --query "ООО МеталлПресс"

# Аутентификация hh.ru (OAuth, одноразово)
python -m auto_screening auth hhru

# Экспорт результатов в CSV
python -m auto_screening export --format csv --date 2026-05-13
```

---

## Риски и запасные планы

| Риск | Вероятность | Митигация |
|------|-------------|-----------|
| Rusprofile закроет публичный доступ | Низкая | Сохранить HTML-фикстуры, перейти на API (если появится) |
| hh.ru блокирует OAuth-приложение | Средняя | Fallback: ручной employer_id + веб-парсинг (Selenium/playwright) |
| Rate limits / anti-bot | Средняя | Задержки между запросами, ротация User-Agent, proxy (если нужно) |
| Yougile API меняется | Низкая | Абстракция через BaseExporter, легко заменить |

---

## Следующий шаг после Этапа 1

**Этап 2: Rusprofile Parser** — написать `RusprofileParser`, протестировать на 5 реальных компаниях, сохранить HTML-фикстуры.

---

*Создано: 2026-05-13*  
*Владимир + Гера (Hermes Agent)*  
*Статус: Draft для согласования*
