# API Endpoints de Job Scraper - Documentación Técnica

## Descripción General

API REST para el sistema Job Scraper. Construida con Laravel, provee endpoints para gestión de usuarios, búsqueda de empleos y manejo de preferencias.

**URL Base**: `http://localhost:8000/api`

**Autenticación**: Autenticación de bot via header `X-Discord-Id` (para endpoints de usuario)

---

## Arquitectura

### Stack
- **Framework**: Laravel 11
- **Base de Datos**: MySQL (vía XAMPP)
- **Cache**: Basado en archivos (sin Redis)
- **Sesión**: Basada en archivos
- **Cola**: Sync (sin workers en background)

### Estructura del Proyecto

```
api/
├── app/
│   ├── Http/
│   │   ├── Controllers/Api/
│   │   │   ├── JobController.php
│   │   │   ├── PreferenceController.php
│   │   │   └── UserController.php
│   │   ├── Middleware/
│   │   │   ├── BotAuth.php
│   │   │   └── RateLimit.php
│   │   └── Resources/
│   │       ├── JobResource.php
│   │       ├── PreferenceResource.php
│   │       └── UserResource.php
│   └── Models/
│       ├── Job.php
│       ├── Portal.php
│       ├── User.php
│       └── UserPreference.php
├── routes/
│   └── api.php
└── database/
    └── migrations/
```

---

## Endpoints API

### Endpoints Públicos

#### `GET /api/health`

Verificación de salud del servicio.

**Autenticación**: Ninguna requerida

**Respuesta** (200):
```json
{
    "status": "ok",
    "timestamp": "2026-07-26T22:00:00+00:00"
}
```

---

#### `GET /api/jobs`

Lista todos los empleos con filtrado opcional.

**Autenticación**: Rate limited (120 req/min por IP)

**Parámetros de Query**:
| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `page` | int | 1 | Número de página |
| `per_page` | int | 15 | Items por página (max 100) |
| `portal_id` | int | null | Filtrar por portal |
| `keyword` | string | null | Buscar en título/empresa/descripción |

**Ejemplo**: `GET /api/jobs?keyword=python&per_page=10`

**Respuesta** (200):
```json
{
    "data": [
        {
            "id": 1,
            "title": "Python Developer",
            "company": "CGI",
            "location": "Halifax, Nova Scotia, Canada",
            "salary": null,
            "url": "https://linkedin.com/jobs/view/...",
            "portal": {"id": 1, "name": "linkedin"},
            "published_at": "2026-06-22T00:00:00+00:00"
        }
    ],
    "meta": {
        "current_page": 1,
        "last_page": 10,
        "per_page": 15,
        "total": 150
    }
}
```

---

#### `GET /api/jobs/{id}`

Obtiene un empleo específico por ID.

**Autenticación**: Rate limited

**Respuesta** (200):
```json
{
    "data": {
        "id": 1,
        "title": "Python Developer",
        "company": "CGI",
        "location": "Halifax, Nova Scotia, Canada",
        "description": "Full job description...",
        "salary": null,
        "url": "https://linkedin.com/jobs/view/...",
        "portal": {"id": 1, "name": "linkedin"},
        "published_at": "2026-06-22T00:00:00+00:00"
    }
}
```

**Respuesta** (404):
```json
{
    "error": "Not Found",
    "message": "Job not found."
}
```

---

### Endpoints Autenticados

Todos los endpoints bajo `/api/users/*` requieren:
- Header `X-Discord-Id` con ID de usuario Discord
- Rate limiting (120 req/min)

---

#### `GET /api/users/{provider}/{id}`

Obtiene perfil de usuario y preferencias.

**Parámetros de Path**:
| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `provider` | string | `discord` o `telegram` |
| `id` | string | ID de usuario específico del provider |

**Ejemplo**: `GET /api/users/discord/536340341914075156`

**Headers**:
```
X-Discord-Id: 536340341914075156
```

**Respuesta** (200):
```json
{
    "data": {
        "id": 1,
        "discord_id": "536340341914075156",
        "username": "username",
        "preferences_count": 2,
        "preferences": [
            {
                "id": 1,
                "keyword": "laravel",
                "location": "colombia",
                "portal_id": null,
                "is_active": true
            }
        ]
    }
}
```

**Respuesta** (404 - Usuario no encontrado):
```json
{
    "error": "Not Found",
    "message": "User not found. Register first with /start."
}
```

---

#### `GET /api/users/{provider}/{id}/matches`

Obtiene empleos que matchean las preferencias del usuario.

**Parámetros de Path**:
- `provider`: `discord` o `telegram`
- `id`: ID de usuario

**Parámetros de Query**:
| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `page` | int | 1 | Número de página |
| `per_page` | int | 15 | Items por página (max 100) |

**Respuesta** (200):
```json
{
    "data": [
        {
            "id": 58,
            "title": "Laravel Developer",
            "company": "Broadsy Technologies",
            "location": "Ahmedabad, Gujarat, India",
            "url": "https://linkedin.com/jobs/view/...",
            "portal": {"id": 1, "name": "linkedin"},
            "published_at": "2026-07-20T00:00:00+00:00"
        }
    ],
    "meta": {
        "current_page": 1,
        "last_page": 1,
        "per_page": 15,
        "total": 1
    },
    "preferences_matched": 2
}
```

**Respuesta** (200 - Sin preferencias):
```json
{
    "data": [...],
    "meta": {...},
    "suggestion": "Set preferences with /set to get personalized results."
}
```

**Respuesta** (404 - Usuario no encontrado):
```json
{
    "error": "Not Found",
    "message": "User not found. Register first with /start."
}
```

---

#### `GET /api/users/{provider}/{id}/preferences`

Lista las preferencias activas del usuario.

**Respuesta** (200):
```json
{
    "data": [
        {
            "id": 1,
            "keyword": "laravel",
            "location": "colombia",
            "portal_id": null,
            "portal": null,
            "min_salary": null,
            "is_active": true,
            "created_at": "2026-07-26T22:00:00+00:00"
        }
    ]
}
```

**Nota**: Solo devuelve preferencias con `is_active=true`.

---

#### `POST /api/users/{provider}/{id}/preferences`

Crea una nueva preferencia.

**Request Body**:
```json
{
    "keyword": "python",
    "location": "colombia",
    "portal_id": null,
    "min_salary": "50000"
}
```

**Todos los campos opcionales** - al menos uno debe ser provisto.

**Validación**:
- `keyword`: string, max 255 caracteres
- `location`: string, max 255 caracteres
- `portal_id`: integer, debe existir en tabla portals
- `min_salary`: string, max 100 caracteres

**Normalización de Case**:
- `keyword` y `location` se convierten a minúsculas y se le hace trim antes de guardar

**Prevención de Duplicados**:
- Si ya existe una preferencia con el mismo keyword, location y portal_id (case-insensitive), devuelve 409 Conflict

**Respuesta** (201):
```json
{
    "data": {
        "id": 2,
        "user_id": 1,
        "keyword": "python",
        "location": "colombia",
        "portal_id": null,
        "portal": null,
        "min_salary": "50000",
        "is_active": true,
        "created_at": "2026-07-26T22:00:00+00:00"
    },
    "message": "Preference created successfully."
}
```

**Respuesta** (409 - Conflicto):
```json
{
    "error": "Conflict",
    "message": "A similar preference already exists.",
    "existing_preference": {...}
}
```

---

#### `DELETE /api/users/{provider}/{id}/preferences/{prefId}`

**Elimina permanentemente una preferencia (hard delete).**

**Respuesta** (200):
```json
{
    "message": "Preference deleted successfully."
}
```

**Respuesta** (404 - No encontrado):
```json
{
    "error": "Not Found",
    "message": "Preference not found."
}
```

**Nota**: Esto es un hard delete - la preferencia se elimina permanentemente de la base de datos. Usa `/prefs` para encontrar IDs de preferencias.

---

## Middleware

### BotAuth

Autentica requests usando headers específicos del provider.

**Headers**:
- Discord: `X-Discord-Id: {user_id}`
- Telegram: `X-Telegram-Id: {user_id}`

**Comportamiento**:
1. Extrae user ID del header
2. Busca o crea usuario en base de datos
3. Adjunta usuario al request

### RateLimit

Previene abuso limitando requests por IP.

**Configuración** (en `RouteServiceProvider`):
```php
RateLimiter::for('bot', function (Request $request) {
    return Limit::perMinute(120)->by($request->ip());
});
```

**Respuesta** (429 - Demasiados Requests):
```json
{
    "message": "Too many attempts."
}
```

---

## Schema de Base de Datos

### Tabla Portals

| Columna | Tipo | Restricciones |
|---------|------|---------------|
| `id` | INT | PRIMARY KEY, AUTO_INCREMENT |
| `name` | VARCHAR(50) | UNIQUE, NOT NULL |
| `base_url` | VARCHAR(255) | NOT NULL |
| `is_active` | TINYINT(1) | DEFAULT 1 |

**Datos Seed**:
| id | name | base_url |
|----|------|----------|
| 1 | linkedin | https://linkedin.com |
| 2 | indeed | https://indeed.com |
| 3 | computrabajo | https://computrabajo.com |

---

### Tabla Jobs

| Columna | Tipo | Restricciones |
|---------|------|---------------|
| `id` | INT | PRIMARY KEY, AUTO_INCREMENT |
| `portal_id` | INT | FOREIGN KEY → portals(id) |
| `external_id` | VARCHAR(255) | NOT NULL |
| `title` | VARCHAR(500) | NOT NULL |
| `company` | VARCHAR(255) | |
| `location` | VARCHAR(255) | |
| `salary` | VARCHAR(255) | |
| `description` | TEXT | |
| `url` | TEXT | |
| `published_at` | TIMESTAMP | |
| `scraped_at` | TIMESTAMP | |
| `created_at` | TIMESTAMP | |
| `updated_at` | TIMESTAMP | |

**Restricción Única**: `(portal_id, external_id)` - previene jobs duplicados

---

### Tabla Users

| Columna | Tipo | Restricciones |
|---------|------|---------------|
| `id` | INT | PRIMARY KEY, AUTO_INCREMENT |
| `telegram_id` | BIGINT | UNIQUE |
| `discord_id` | VARCHAR(50) | UNIQUE |
| `username` | VARCHAR(255) | |
| `created_at` | TIMESTAMP | |
| `updated_at` | TIMESTAMP | |

**Restricción**: Al menos uno de `telegram_id` o `discord_id` debe estar seteado.

---

### Tabla User Preferences

| Columna | Tipo | Restricciones |
|---------|------|---------------|
| `id` | INT | PRIMARY KEY, AUTO_INCREMENT |
| `user_id` | INT | FOREIGN KEY → users(id) ON DELETE CASCADE |
| `keyword` | VARCHAR(255) | |
| `location` | VARCHAR(255) | |
| `portal_id` | INT | FOREIGN KEY → portals(id) SET NULL |
| `min_salary` | VARCHAR(100) | |
| `is_active` | TINYINT(1) | DEFAULT 1 |
| `created_at` | TIMESTAMP | |
| `updated_at` | TIMESTAMP | |

---

## Query Scopes (Modelo Job)

### `scopeKeyword($query, ?string $keyword)`

Búsqueda case-insensitive en título, empresa y descripción.

```php
// SQL generado:
WHERE (LOWER(title) LIKE '%python%'
   OR LOWER(company) LIKE '%python%'
   OR LOWER(description) LIKE '%python%')
```

### `scopeLocation($query, ?string $location)`

Matching de ubicación case-insensitive.

```php
// SQL generado:
WHERE location LIKE '%Colombia%'
```

### `scopeByPortal($query, ?int $portalId)`

Filtra por portal. Si `$portalId` es null, devuelve todos los portales.

```php
// Si portalId es null: devuelve query sin cambios (matchea todos)
// Si portalId está seteado: WHERE portal_id = ?
```

---

## Manejo de Errores

### Formato Estándar de Respuesta de Error

```json
{
    "error": "Tipo de Error",
    "message": "Mensaje legible para humanos"
}
```

### Códigos de Estado HTTP

| Código | Significado | Cuándo se Usa |
|-------|-------------|---------------|
| 200 | OK | GET, PUT, DELETE exitoso |
| 201 | Creado | POST exitoso |
| 400 | Bad Request | Parámetros inválidos |
| 404 | No Encontrado | Recurso no existe |
| 409 | Conflicto | Preferencia duplicada |
| 429 | Demasiados Requests | Rate limit excedido |
| 500 | Error Interno | Error inesperado |

---

## Configuración

### Variables de Entorno (.env)

```env
APP_NAME=JobScraperAPI
APP_ENV=local
APP_KEY=base64:...
APP_DEBUG=true
APP_URL=http://localhost:8000

DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=job_scraper
DB_USERNAME=root
DB_PASSWORD=

CACHE_STORE=file
SESSION_DRIVER=file
QUEUE_CONNECTION=sync
```

**Importante**: Usar `file` para cache y sesión para evitar dependencia de base de datos para estas funcionalidades.

---

## Detalles de Rate Limiting

### Implementación

Rate limiting usa el `RateLimiter` de Laravel con cache de base de datos.

**Formato de Key**: `ip:{ip_address}`

**Límite**: 120 requests por minuto por IP

**Tabla de Cache** (creada manualmente):
```sql
CREATE TABLE cache (
    `key` VARCHAR(255) PRIMARY KEY,
    `value` LONGTEXT,
    `expiration` INT
);
```

---

## Testing de la API

### Usando curl

```bash
# Verificación de salud
curl http://localhost:8000/api/health

# Obtener perfil de usuario
curl -H "X-Discord-Id: 536340341914075156" \
     http://localhost:8000/api/users/discord/536340341914075156

# Obtener matches de jobs
curl -H "X-Discord-Id: 536340341914075156" \
     "http://localhost:8000/api/users/discord/536340341914075156/matches?page=1"

# Crear preferencia
curl -X POST \
     -H "Content-Type: application/json" \
     -H "X-Discord-Id: 536340341914075156" \
     -d '{"keyword":"python","location":"Colombia"}' \
     http://localhost:8000/api/users/discord/536340341914075156/preferences

# Eliminar preferencia
curl -X DELETE \
     -H "X-Discord-Id: 536340341914075156" \
     http://localhost:8000/api/users/discord/536340341914075156/preferences/1
```

### Usando Python

```python
import requests

headers = {"X-Discord-Id": "536340341914075156"}

# Obtener matches
r = requests.get(
    "http://localhost:8000/api/users/discord/536340341914075156/matches",
    headers=headers
)
print(r.json())

# Crear preferencia
r = requests.post(
    "http://localhost:8000/api/users/discord/536340341914075156/preferences",
    headers=headers,
    json={"keyword": "python", "location": "Colombia"}
)
print(r.status_code)
```

---

## Mejoras Futuras

1. **Autenticación OAuth**: Reemplazar auth basada en headers con OAuth proper
2. **Soporte WebSocket**: Notificaciones de jobs en tiempo real
3. **Alertas de Jobs**: Notificaciones por email/Telegram para nuevos jobs que matchean
4. **Analíticas**: Tendencias del mercado laboral y estadísticas
5. **Exportación**: Exportar jobs en CSV/PDF
