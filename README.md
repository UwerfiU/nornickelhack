# nornickelhack — «Фабрика гипотез»

Хакатон-проект по кейсу **«Фабрика гипотез»**: интеллектуальный инструмент
генерации и обоснования исследовательских гипотез для научно-исследовательских
лабораторий на базе отраслевой документации (металлургия и обогащение
полезных ископаемых).

## Идея

Система строит **граф причинно-следственных связей** по базе знаний (отчёты,
технологические регламенты, геокниги по обогащению, металлургии благородных
металлов, извлечению золота и серебра) и на его основе отвечает на запросы
вида «как влияет X на свойство Y», предлагая:

- **подтверждённые цепочки** — связи, извлечённые прямо из документов;
- **гипотезы** — связи, перенесённые с похожих объектов (с оценкой
  применимости);
- **рекомендации** по достижению целевого свойства/KPI.

Каждый ответ сопровождён контекстом, из которого были извлечены связи
(интерпретируемость — ключевое требование кейса).

## Пайплайн

```
Markdown-документы (src/output_md/)
        │  MarkdownChunker (по заголовкам)
        ▼
SQLite chunks.db (документы + чанки)
        │  LLM: STATEMENT_EXTRACTOR  → причинно-следственные связи
        │  LLM: STATEMENT_NORMALIZE  → нормализация сущностей
        ▼
Neo4j — граф связей (Action / Property / Effect / Object)
        ▲
        │  пользовательский вопрос
        │  LLM: ENTITY_EXTRACTOR → (object, property)
        │  format_full_analysis → контекст цепочек из графа
        │  LLM: HYPOTHESIS_GENERATOR → обоснование + гипотезы + рекомендации
        ▼
      ответ
```

## Структура

```
backend/
├── run.py                     # запуск uvicorn (порт 7000)
├── requirements.txt
├── .example.env               # шаблон конфигурации
├── static/index.html          # мини-веб-интерфейс (http://localhost:7000/ui)
└── src/
    ├── main.py                # FastAPI: auth + users + pipeline, CORS для фронта
    ├── core/config.py         # настройки + системные промпты LLM-пайплайна
    ├── modules/
    │   ├── repository/        # chunker, SQLite-хранилище чанков
    │   └── sevices/
    │       ├── graph.py       # Neo4jCauseGraph: CRUD графа причин,
    │       │                  #   format_full_analysis — контекст для LLM
    │       ├── agents.py      # обёртка над LLM-клиентом (OpenAI-совместимый API)
    │       └── pipe.py        # (черновик) высокоуровневый пайплайн запроса
    ├── routers/pipeline.py    # POST /pipeline/init, POST /pipeline/query, GET /pipeline/docs
    ├── routers/users.py       # CRUD пользователей
    ├── auth/                  # JWT-аутентификация (authx), регистрация/логин
    ├── output_md/             # база знаний: 4 документа по металлургии/обогащению
    └── docs/                  # исходные (очищенные от колонтитулов) версии документов
```

## Технологии

Python 3.x, FastAPI + Uvicorn, SQLAlchemy (aiosqlite), authx (JWT),
Neo4j (граф знаний), любой OpenAI-совместимый LLM-эндпоинт
(`LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL`).

## Запуск

```bash
cd backend
pip install -r requirements.txt

# 1. Конфигурация
cp .example.env .env    # SECRET_KEY, ключи LLM, адрес Neo4j

# 2. Поднять Neo4j (например, docker run -p7687:7687 neo4j:5)

# 3. Backend (порт 7000)
python run.py

# 4. Веб-интерфейс
# открыть http://localhost:7000/ui — регистрация, кнопка «Подготовить базу»
# (init: chunking → извлечение связей → загрузка в Neo4j), затем запрос гипотез.
```

### REST API

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/auth/register`, `/auth/login` | регистрация / вход (JWT) |
| POST | `/pipeline/init` | индексация базы знаний и построение графа (требует Neo4j и LLM) |
| POST | `/pipeline/query` | `{"question": "...", "context": ""}` → ответ с гипотезами |
| GET  | `/pipeline/docs` | список документов базы знаний |
| ...  | `/users/*` | управление пользователями |

Все эндпоинты `/pipeline/*` и `/users/*` закрыты JWT-аутентификацией
(`Authorization: Bearer <token>`).