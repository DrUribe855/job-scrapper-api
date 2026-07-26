# Schema de Base de Datos - Job Scraper API

## Descripción General

La base de datos usa **MySQL** con las siguientes tablas:
- `portals` - Portales de empleo soportados
- `jobs` - Listados de empleos extraídos
- `users` - Usuarios del bot (Discord/Telegram)
- `user_preferences` - Preferencias de búsqueda de usuario
- `cache` - Cache de Laravel (para rate limiting)

---

## Diagrama de Entidad Relación

```
┌─────────────────┐       ┌─────────────────────┐
│    portals      │       │        users        │
├─────────────────┤       ├─────────────────────┤
│ id (PK)         │       │ id (PK)             │
│ name            │       │ telegram_id (UQ)     │
│ base_url        │       │ discord_id (UQ)      │
│ is_active       │       │ username            │
└─────────────────┘       │ created_at          │
        │                 │ updated_at          │
        │                 └──────────┬──────────┘
        │                            │
        │ 1:N                        │ 1:N
        ▼                            ▼
┌─────────────────┐       ┌─────────────────────────┐
│      jobs       │       │   user_preferences      │
├─────────────────┤       ├─────────────────────────┤
│ id (PK)         │       │ id (PK)                 │
│ portal_id (FK)  │       │ user_id (FK)            │
│ external_id     │       │ keyword                 │
│ title           │       │ location                │
│ company         │       │ portal_id (FK, nullable)│
│ location        │       │ min_salary             │
│ salary          │       │ is_active              │
│ description     │       │ created_at             │
│ url             │       │ updated_at             │
│ published_at    │       └─────────────────────────┘
│ scraped_at      │
│ created_at      │
│ updated_at      │
└─────────────────┘
```

---

## Tablas

### 1. portals

Almacena los portales de empleo soportados.

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Primary key |
| `name` | VARCHAR(50) | UNIQUE, NOT NULL | Nombre del portal (ej: "linkedin") |
| `base_url` | VARCHAR(255) | NOT NULL | URL base del portal |
| `is_active` | TINYINT(1) | DEFAULT 1 | Si el portal está activo |

**Datos Seed**:

| id | name | base_url | is_active |
|----|------|----------|-----------|
| 1 | linkedin | https://linkedin.com | 1 |
| 2 | indeed | https://indeed.com | 1 |
| 3 | computrabajo | https://computrabajo.com | 1 |

**Índices**:
- PRIMARY KEY en `id`
- UNIQUE INDEX en `name`

---

### 2. jobs

Almacena los listados de empleos extraídos.

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Primary key |
| `portal_id` | INT | FK → portals(id) | Portal origen |
| `external_id` | VARCHAR(255) | NOT NULL | ID de empleo específico del portal |
| `title` | VARCHAR(500) | NOT NULL | Título del empleo |
| `company` | VARCHAR(255) | | Nombre de empresa |
| `location` | VARCHAR(255) | | Ubicación del empleo |
| `salary` | VARCHAR(255) | | Salario/tasa (si está disponible) |
| `description` | TEXT | | Descripción completa del empleo |
| `url` | TEXT | | Link al posting del empleo |
| `raw_data` | JSON | | Datos crudos del scraping |
| `published_at` | TIMESTAMP | | Cuándo fue publicado (en el portal) |
| `scraped_at` | TIMESTAMP | | Cuándo fue extraído |
| `created_at` | TIMESTAMP | | Hora de creación del registro |
| `updated_at` | TIMESTAMP | | Hora de actualización del registro |

**Índices**:
- PRIMARY KEY en `id`
- UNIQUE INDEX en `(portal_id, external_id)` - Previene jobs duplicados
- INDEX en `portal_id`
- INDEX en `published_at`
- INDEX en `title` (para búsquedas por keyword)

**Foreign Keys**:
- `portal_id` → `portals(id)` ON DELETE RESTRICT

**Ejemplo de Fila**:

| campo | valor |
|-------|-------|
| id | 1 |
| portal_id | 1 |
| external_id | linkedin_faa66c1856fd6f36 |
| title | Python Developer |
| company | CGI |
| location | Halifax, Nova Scotia, Canada |
| salary | NULL |
| description | We are looking for... |
| url | https://linkedin.com/jobs/view/... |
| published_at | 2026-06-22 00:00:00 |
| scraped_at | 2026-07-26 22:00:00 |

---

### 3. users

Almacena usuarios del bot (Discord o Telegram).

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Primary key |
| `telegram_id` | BIGINT | UNIQUE | ID de usuario Telegram |
| `discord_id` | VARCHAR(50) | UNIQUE | ID de usuario Discord |
| `username` | VARCHAR(255) | | Username (de la plataforma) |
| `created_at` | TIMESTAMP | | Hora de creación del registro |
| `updated_at` | TIMESTAMP | | Hora de actualización del registro |

**Índices**:
- PRIMARY KEY en `id`
- UNIQUE INDEX en `telegram_id` (si no es null)
- UNIQUE INDEX en `discord_id` (si no es null)

**Restricciones**:
- Al menos uno de `telegram_id` o `discord_id` debe estar seteado

**Ejemplo de Fila**:

| campo | valor |
|-------|-------|
| id | 1 |
| telegram_id | NULL |
| discord_id | 536340341914075156 |
| username | username |
| created_at | 2026-07-26 20:00:00 |

---

### 4. user_preferences

Almacena las preferencias de búsqueda de empleo del usuario.

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Primary key |
| `user_id` | INT | FK → users(id) | Usuario dueño |
| `keyword` | VARCHAR(255) | | Palabra clave (ej: "python") |
| `location` | VARCHAR(255) | | Ubicación del empleo |
| `portal_id` | INT | FK → portals(id), SET NULL | Portal específico (null = cualquiera) |
| `min_salary` | VARCHAR(100) | | Salario mínimo |
| `is_active` | TINYINT(1) | DEFAULT 1 | Flag activo (soft delete) |
| `created_at` | TIMESTAMP | | Hora de creación del registro |
| `updated_at` | TIMESTAMP | | Hora de actualización del registro |

**Índices**:
- PRIMARY KEY en `id`
- INDEX en `user_id`
- INDEX en `is_active`

**Foreign Keys**:
- `user_id` → `users(id)` ON DELETE CASCADE
- `portal_id` → `portals(id)` ON DELETE SET NULL

**Normalización**:
- `keyword` y `location` se guardan en **minúsculas**
- Comparación usa matching **case-insensitive**

**Ejemplo de Fila**:

| campo | valor |
|-------|-------|
| id | 1 |
| user_id | 1 |
| keyword | laravel |
| location | colombia |
| portal_id | NULL |
| min_salary | 50000 |
| is_active | 1 |
| created_at | 2026-07-26 21:00:00 |

---

### 5. cache

Tabla de cache de Laravel para rate limiting.

| Columna | Tipo | Restricciones | Descripción |
|---------|------|---------------|-------------|
| `key` | VARCHAR(255) | PK | Clave de cache |
| `value` | LONGTEXT | | Valor cacheado |
| `expiration` | INT | | Timestamp Unix de expiración |

**Creada manualmente** (no vía migraciones Laravel):

```sql
CREATE TABLE cache (
    `key` VARCHAR(255) PRIMARY KEY,
    `value` LONGTEXT,
    `expiration` INT
);
CREATE INDEX cache_expiration ON cache(expiration);
```

---

## Migraciones

### Migraciones Laravel

Ubicadas en `api/database/migrations/`:

| Archivo | Crea |
|---------|------|
| `2024_01_01_000001_create_portals_table.php` | portals |
| `2024_01_01_000002_create_jobs_table.php` | jobs |
| `2024_01_01_000003_create_users_table.php` | users |
| `2024_01_01_000004_create_user_preferences_table.php` | user_preferences |

### Migraciones SQL Raw

Ubicadas en `database/migrations/`:

| Archivo | Descripción |
|---------|-------------|
| `001_create_database.sql` | Crea la base de datos |
| `002_create_tables.sql` | Crea todas las tablas |
| `003_seed_portals.sql` | Popula datos de portales |
| `004_create_cache_table.sql` | Crea tabla de cache |

---

## Consultas Comunes

### Contar Jobs por Portal

```sql
SELECT p.name, COUNT(j.id) as job_count
FROM portals p
LEFT JOIN jobs j ON p.id = j.portal_id
GROUP BY p.id;
```

### Encontrar Jobs que Matchean Preferencias de Usuario

```sql
SELECT j.*
FROM jobs j
JOIN user_preferences up ON (
    (up.portal_id IS NULL OR up.portal_id = j.portal_id)
    AND LOWER(j.title) LIKE CONCAT('%', LOWER(up.keyword), '%')
)
WHERE up.user_id = 1
  AND up.is_active = 1;
```

### Encontrar Jobs Duplicados

```sql
SELECT portal_id, external_id, COUNT(*) as cnt
FROM jobs
GROUP BY portal_id, external_id
HAVING cnt > 1;
```

### Eliminar Preferencias Inactivas

```sql
DELETE FROM user_preferences WHERE is_active = 0;
```

### Obtener Jobs Publicados Hoy

```sql
SELECT * FROM jobs
WHERE DATE(published_at) = CURDATE();
```

---

## Consideraciones de Performance

### Índices

Los siguientes índices están creados para performance:

1. **(portal_id, external_id)** en jobs - Restricción única para deduplicación
2. **portal_id** en jobs - Para queries específicas por portal
3. **published_at** en jobs - Para queries cronológicas
4. **title** en jobs - Para búsquedas por keyword
5. **user_id** en user_preferences - Para lookups de preferencias de usuario
6. **is_active** en user_preferences - Para filtrar preferencias activas

### Optimización de Queries

1. **Keyword Search**: Usa función `LOWER()`, considerar agregar columna generada para búsqueda case-insensitive en producción
2. **Paginación**: Siempre usar columnas indexadas para ORDER BY
3. **Joins**: Asegurar que las foreign keys tengan índices correspondientes

---

## Backup y Restauración

### Backup

```bash
mysqldump -u root job_scraper > backup.sql
```

### Restauración

```bash
mysql -u root job_scraper < backup.sql
```

### Backup Selectivo (Solo Jobs)

```bash
mysqldump -u root job_scraper jobs > jobs_backup.sql
```

---

## Cambios Futuros de Schema

### Planificados

1. **Remover columna `is_active`** de `user_preferences` (reemplazada por hard delete)
   - Migración: Dropear columna después de confirmar sin dependencias
   - Impacto: Bajo - la columna no se usa para queries

2. **Agregar índice `users.telegram_id`** (si se implementa bot Telegram)
   - Migración: Agregar UNIQUE INDEX
   - Impacto: Bajo - tabla es pequeña

3. **Agregar índice full-text en `jobs.location`** para búsqueda avanzada por ubicación
   - Migración: Agregar FULLTEXT INDEX
   - Impacto: Medio - acelera búsquedas por ubicación

### Considerados

1. **Categorías/tags de jobs** - Relación muchos a muchos
2. **Postulaciones de usuarios** - Registrar a qué jobs se postuló
3. **Alertas de jobs** - Preferencias de notificación programada
4. **Historial de ejecución del scraper** - Log de auditoría para operaciones de scraping
