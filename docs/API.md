# Documentación de la API — NE Bot Messages API

Documentación interactiva autogenerada disponible en `/docs` (Swagger UI) y `/redoc`
una vez que el servicio está corriendo.

## Base URL

```
http://localhost:8000
```

## Autenticación

Todos los endpoints bajo el prefijo `/api` requieren el header `X-API-Key` con el
valor configurado en la variable de entorno `API_KEY`.

```
X-API-Key: <tu-api-key>
```

Si el header falta o la clave es inválida, la API responde `401 Unauthorized`:

```json
{
  "status": "error",
  "error": {
    "code": "ERROR",
    "message": "API key inválida",
    "details": "API key inválida"
  }
}
```

Los endpoints `GET /` y `GET /health` **no** requieren autenticación.

## Formato de respuestas exitosas

Toda respuesta exitosa de `/api/messages` viene envuelta así:

```json
{
  "status": "success",
  "data": { ... }
}
```

En los endpoints de listado y búsqueda, `data` es un objeto paginado:

```json
{
  "status": "success",
  "data": {
    "items": [ /* MessageResponse[] */ ],
    "total": 37,
    "limit": 10,
    "offset": 0
  }
}
```

`total` es la cantidad de registros que coinciden con los filtros aplicados (sin
paginar), por lo que el cliente puede calcular cuántas páginas quedan, p. ej.
`hay_mas = offset + limit < total`.

## Límites de tasa (rate limiting)

Cada IP cliente tiene los siguientes límites por endpoint:

| Endpoint                              | Límite       |
|----------------------------------------|--------------|
| `POST /api/messages`                   | 60/minuto    |
| `GET /api/messages/{session_id}`       | 60/minuto    |
| `GET /api/messages/{session_id}/search`| 600/minuto   |

Al exceder el límite, la API responde `429 Too Many Requests`:

```json
{
  "error": "Rate limit exceeded: 60 per 1 minute"
}
```

## Formato de errores

Salvo el `429` (que usa el formato propio de la librería de rate limiting), todos los
errores siguen esta forma homogénea:

```json
{
  "status": "error",
  "error": {
    "code": "INVALID_FORMAT",
    "message": "Descripción corta del error",
    "details": "Detalle adicional o null"
  }
}
```

### Códigos de error

| Código                  | HTTP status | Cuándo ocurre                                                                 |
|--------------------------|-------------|---------------------------------------------------------------------------------|
| `INVALID_REQUEST`        | 400         | El JSON no cumple el esquema (campo faltante, tipo incorrecto, `q` vacío en búsqueda). |
| `INVALID_FORMAT`         | 422         | Se viola una regla de negocio: `sender` inválido, contenido vacío, contenido con palabras bloqueadas, o `message_id` duplicado. |
| `ERROR`                  | 401 / otros | Errores HTTP genéricos, p. ej. autenticación fallida.                          |
| `INTERNAL_SERVER_ERROR`  | 500         | Error no controlado en el servidor.                                            |

## Endpoints

### `GET /`

Verifica que el servicio está corriendo. No requiere autenticación.

**Response `200 OK`:**

```json
{ "message": "NE Bot API is running" }
```

### `GET /health`

Health check. No requiere autenticación.

**Response `200 OK`:**

```json
{ "status": "ok" }
```

### `POST /api/messages`

Valida, procesa y persiste un mensaje de chat.

**Headers:** `X-API-Key: <api-key>`

**Request body:**

| Campo        | Tipo               | Requerido | Descripción                              |
|--------------|---------------------|-----------|--------------------------------------------|
| `message_id` | `string`             | Sí        | Identificador único del mensaje.            |
| `session_id` | `string`             | Sí        | Identificador de la sesión.                 |
| `content`    | `string`             | Sí        | Contenido del mensaje (no puede estar vacío ni contener palabras bloqueadas). |
| `timestamp`  | `datetime` (ISO 8601)| Sí        | Momento en que se envió el mensaje.          |
| `sender`     | `"user"` \| `"system"`| Sí       | Quién envió el mensaje.                     |

```json
{
  "message_id": "msg-123456",
  "session_id": "session-abcdef",
  "content": "Hola, ¿cómo puedo ayudarte hoy?",
  "timestamp": "2023-06-15T14:30:00Z",
  "sender": "system"
}
```

**Response `201 Created`:**

```json
{
  "status": "success",
  "data": {
    "message_id": "msg-123456",
    "session_id": "session-abcdef",
    "content": "Hola, ¿cómo puedo ayudarte hoy?",
    "timestamp": "2023-06-15T14:30:00Z",
    "sender": "system",
    "metadata": {
      "word_count": 6,
      "character_count": 32,
      "processed_at": "2023-06-15T14:30:01Z"
    }
  }
}
```

**Errores posibles:** `400 INVALID_REQUEST` (payload malformado), `422 INVALID_FORMAT`
(`sender` inválido, contenido vacío, contenido con palabras bloqueadas, `message_id`
duplicado), `401` (falta o es inválida la API key), `429` (límite de tasa excedido).

### `GET /api/messages/{session_id}`

Lista los mensajes de una sesión, ordenados por `timestamp` descendente.

**Headers:** `X-API-Key: <api-key>`

**Path params:**

- `session_id` (`string`, requerido)

**Query params:**

| Parámetro | Tipo               | Default | Descripción                          |
|-----------|---------------------|---------|-----------------------------------------|
| `limit`   | `int` (1–100)        | `10`    | Cantidad máxima de resultados.          |
| `offset`  | `int` (≥ 0)          | `0`     | Cantidad de resultados a saltar.        |
| `sender`  | `"user"` \| `"system"`| —      | Filtra por remitente.                   |

**Response `200 OK`:** objeto paginado (ver [Formato de respuestas exitosas](#formato-de-respuestas-exitosas)),
con `items` en el mismo formato que la respuesta de `POST /api/messages`.

```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "message_id": "msg-123456",
        "session_id": "session-abcdef",
        "content": "Hola, ¿cómo puedo ayudarte hoy?",
        "timestamp": "2023-06-15T14:30:00Z",
        "sender": "system",
        "metadata": {
          "word_count": 6,
          "character_count": 32,
          "processed_at": "2023-06-15T14:30:01Z"
        }
      }
    ],
    "total": 1,
    "limit": 10,
    "offset": 0
  }
}
```

### `GET /api/messages/{session_id}/search`

Busca mensajes por contenido dentro de una sesión (coincidencia parcial, sin distinguir
mayúsculas/minúsculas).

**Headers:** `X-API-Key: <api-key>`

**Path params:**

- `session_id` (`string`, requerido)

**Query params:**

| Parámetro | Tipo               | Default | Descripción                                   |
|-----------|---------------------|---------|---------------------------------------------------|
| `q`       | `string` (requerido, no vacío) | —  | Texto a buscar dentro del contenido del mensaje. |
| `limit`   | `int` (1–100)        | `10`    | Cantidad máxima de resultados.                    |
| `offset`  | `int` (≥ 0)          | `0`     | Cantidad de resultados a saltar.                  |
| `sender`  | `"user"` \| `"system"`| —      | Filtra por remitente.                             |

**Response `200 OK`:** mismo formato paginado que `GET /api/messages/{session_id}`.
Devuelve `items: []` y `total: 0` si no hay coincidencias.

**Errores posibles:** `400 INVALID_REQUEST` si `q` está vacío.

## Ejemplos con `curl`

```bash
# Crear un mensaje
curl -X POST http://localhost:8000/api/messages \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "message_id": "msg-123456",
    "session_id": "session-abcdef",
    "content": "Hola, ¿cómo puedo ayudarte hoy?",
    "timestamp": "2023-06-15T14:30:00Z",
    "sender": "system"
  }'

# Listar mensajes de una sesión
curl -H "X-API-Key: $API_KEY" \
  "http://localhost:8000/api/messages/session-abcdef?limit=10&offset=0"

# Buscar mensajes por contenido
curl -H "X-API-Key: $API_KEY" \
  "http://localhost:8000/api/messages/session-abcdef/search?q=ayuda"
```
