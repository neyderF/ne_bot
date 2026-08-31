# NE Bot Messages API

API simple para recibir, validar, procesar y consultar mensajes de chat, construida con
FastAPI, SQLAlchemy (async) y SQLite.

## Descripción general

El servicio expone endpoints para:

- Recibir mensajes de chat (`POST /api/messages`), validando su formato y filtrando
  contenido inapropiado.
- Consultar los mensajes de una sesión (`GET /api/messages/{session_id}`), con
  paginación (`limit`/`offset`) y filtrado por remitente (`sender`).
- Buscar mensajes por contenido dentro de una sesión (`GET /api/messages/{session_id}/search`).

Cada mensaje procesado se enriquece con metadatos (`word_count`, `character_count`,
`processed_at`) y se persiste en SQLite. Todos los endpoints bajo `/api` requieren
autenticación por API key y están protegidos por límites de tasa (rate limiting).

Ver la documentación completa de endpoints, esquemas y códigos de error en
[docs/API.md](docs/API.md).

## Arquitectura

El código sigue una separación de responsabilidades por capas (controlador → servicio →
repositorio), inyectadas mediante `Depends` de FastAPI:

```
app/
├── main.py                # app FastAPI, middlewares, exception handlers, lifespan
├── core/
│   ├── config.py           # Settings (pydantic-settings) desde entorno/.env
│   ├── database.py         # engine async, sessionmaker, init_db, get_db
│   ├── error_model.py       # RulesValidationError (violaciones de reglas de negocio)
│   ├── rate_limiter.py       # instancia de slowapi.Limiter
│   └── security.py           # authenticate() -> valida el header X-API-Key
└── messages/
    ├── router.py            # controladores HTTP (endpoints)
    ├── dependencies.py       # inyección de repository/service
    ├── service.py            # reglas de negocio, validación y metadatos
    ├── repository.py         # acceso a datos vía SQLAlchemy async
    ├── mappers.py             # MessageModel -> MessageResponse
    ├── models.py              # modelo ORM (tabla messages)
    └── schemas.py             # esquemas Pydantic de entrada/salida
```

Los controladores (`router.py`) solo orquestan HTTP; la validación de reglas de negocio
vive en `service.py`, y el acceso a datos está aislado en `repository.py`. Esto permite
testear el servicio con un repositorio mockeado (ver sección de Pruebas).

## Requisitos

- Python 3.12+

## Configuración del entorno

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt  # incluye dependencias de producción + pruebas
```

### Variables de entorno

Se cargan desde el entorno o desde un archivo `.env` en la raíz del proyecto:

| Variable       | Descripción                                                        | Requerida | Default                            |
|----------------|---------------------------------------------------------------------|-----------|-------------------------------------|
| `API_KEY`      | Clave requerida en el header `X-API-Key` para los endpoints `/api/*` | Sí        | —                                    |
| `DATABASE_URL` | URL de conexión SQLAlchemy (async)                                  | No        | `sqlite+aiosqlite:///./messages.db` |
| `CORS_ORIGINS` | Orígenes permitidos por CORS (lista JSON)                            | No        | `["*"]`                             |
| `LOG_LEVEL`    | Nivel de logging                                                     | No        | `INFO`                              |

Ejemplo de `.env`:

```bash
API_KEY=mi-super-api-key-123
```

## Ejecución

```bash
uvicorn app.main:app --reload
```


La API queda disponible en `http://localhost:8000`. La documentación interactiva
(Swagger UI) está en `http://localhost:8000/docs`.

### Con Docker

```bash
docker build -t ne-bot .
docker run -p 8000:8000 --env-file .env ne-bot
```

## Documentación de la API

Ver [docs/API.md](docs/API.md) para el detalle completo de endpoints, autenticación,
paginación, límites de tasa y formato de errores.

## Pruebas

```bash
pytest
```

La suite está organizada en dos carpetas:

```
tests/
├── conftest.py       # fixtures compartidas (db_session, client, unauthenticated_client)
├── unit/             # dependencias mockeadas (AsyncMock), sin tocar la base de datos
└── integration/      # DB SQLite real en memoria + TestClient (stack HTTP completo)
```

La configuración en `pytest.ini` ejecuta la suite con cobertura (`--cov=app
--cov-report=term-missing`). El pipeline de CI (`.github/workflows/ci.yml`) falla si la
cobertura baja del 80% (`--cov-fail-under=80`).

## CI

`.github/workflows/ci.yml` instala las dependencias de desarrollo y ejecuta `pytest`
con cobertura mínima del 80% en cada push/PR a `main`/`master`.

