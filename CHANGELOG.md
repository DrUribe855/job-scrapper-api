# Historial de Cambios

Todos los cambios notables del proyecto **Job Scraper API** están documentados en este archivo.

## [2.0.0] - 2026-07-26

### Agregado

- **Bot Discord (JobScout)** - Bot conectado a Discord (JobScout#5616)
  - Todos los comandos ahora usan el patrón `defer()` para evitar el timeout de 3 segundos de Discord
  - Soporta respuestas efímeras (visibles solo para el usuario)

- **Mejora de Paginación** - `/buscar` ahora muestra hasta 10 empleos por página (antes 5)

- **Búsqueda Case-Insensitive** - Todas las búsquedas de keywords son ahora case-insensitive
  - Preferencias guardadas en minúsculas
  - Búsqueda usa `LOWER()` en consultas SQL
  - "LARAVEL" y "laravel" se tratan idénticamente

- **Hard Delete para Preferencias** - Eliminar una preferencia la elimina completamente de la base de datos
  - Antes usaba soft delete (is_active=false)
  - Sin audit trail, pero implementación más simple

- **Filtro Soft Delete** - `/prefs` ahora solo muestra preferencias activas (is_active=true)
  - Antes mostraba todas las preferencias incluyendo las inactivas

### Cambiado

#### Scraper de LinkedIn - Actualización Mayor

LinkedIn cambió significativamente su estructura HTML. El scraper fue actualizado:

**Selectores Anteriores (rotos):**
- Job cards: `job-card-container`, `job-card-list`
- Título: `job-card-list__title`
- Job ID: atributo `data-job-id` (numérico)

**Selectores Actuales (funcionando):**
- Job cards: `job-search-card`, `base-search-card`
- Título: `base-card__full-link`
- Empresa: `hidden-nested-link`
- Ubicación: `job-search-card__location`
- Job ID: Extraído del slug URL usando hash MD5

**¿Por qué MD5 para Job IDs?**
LinkedIn ya no provee IDs numéricos de jobs. En cambio, los IDs están embebidos en el slug URL del job (ej: `/jobs/view/python-backend-at-capgemini-4441605706`). Extraemos esto y creamos un hash para unicidad.

#### Comportamiento del Filtro de Ubicación
- **El filtro "remote" es ignorado por LinkedIn** - LinkedIn no filtra por ubicación "remote"
- **Solución**: Al hacer scraping, si la ubicación es "remote", no la pasamos a la URL
- **Workaround del usuario**: Usar ubicaciones específicas como "Colombia", "Buenos Aires", "Madrid" para filtrado por ubicación

#### Matching de Portal ID
- Antes, las preferencias de usuario con un portal_id específico solo matcheaban jobs de ese portal
- Ahora, si portal_id es NULL, matchea jobs de CUALQUIER portal
- Esto permite flexibilidad al hacer scraping desde múltiples portales

### Corregido

1. **Error "La aplicación no respondió" de Discord**
   - Causa: Comandos `/set` y `/delete` tomaban más de 3 segundos en responder
   - Solución: Usar patrón `defer()` + `followup.send()`

2. **Preferencias Eliminadas Aún Mostradas**
   - Causa: Soft delete ponía `is_active=false` pero `/prefs` no filtraba
   - Solución: Agregado `where('is_active', true)` al listado de preferencias

3. **Preferencias Duplicadas No Prevenidas**
   - Causa: Case sensitivity permitía "Laravel" y "laravel" como preferencias diferentes
   - Solución: Normalizar a minúsculas al guardar y al consultar

### Deprecated
- Columna `is_active` en tabla `user_preferences` (todavía presente pero ya no se usa para soft delete)

### Removido
- Comportamiento de soft delete (reemplazado por hard delete)

### Pendiente (No Implementado)

1. **Scraper CompuTrabajo**
   - Estado: Error 404
   - Problema: El portal cambió su estructura de URL
   - Formato URL cambió: `computrabajo.com/k-{keyword}.htm` ya no funciona
   - Necesita re-investigación del formato actual de URL

2. **Remover Columna `is_active`**
   - Migración futura para eliminar la columna sin uso
   - Actualmente mantenida para uso potencial futuro

3. **Filtro Client-Side para "remote"**
   - Enhancement opcional para filtrar jobs que contengan "remote" en el campo ubicación después del scraping
   - No implementado aún

## [1.0.0] - 2026-07-26

### Agregado
- Estructura inicial del proyecto
- API Laravel con migraciones de base de datos
- Scraper Python para LinkedIn, Indeed, CompuTrabajo
- Bot Discord con comandos: `/start`, `/set`, `/prefs`, `/delete`, `/buscar`, `/help`
- Schema de base de datos MySQL (portals, jobs, users, user_preferences)
- Scheduler para scraping automatizado

---

## Notas de Migración

### Actualizando de v1.0.0 a v2.0.0

1. **Base de Datos**: No necesita migración. La columna `is_active` permanece pero no se usa para eliminación
2. **Entorno**: Asegurar `CACHE_STORE=file` y `SESSION_DRIVER=file` en `.env`
3. **Bot Discord**: Reiniciar el bot para aplicar los cambios de código
4. **Ejecutar scraper**: `python run.py --portal=linkedin --keyword=tu-keyword`

### Limitaciones Conocidas

1. **Rate Limiting de LinkedIn**: LinkedIn puede bloquear el scraping después de muchas solicitudes
   - Mitigación: Usar proxies, agregar delays entre solicitudes

2. **Ubicación "remote"**: LinkedIn ignora este filtro completamente
   - Workaround: Usar ubicaciones específicas o dejar vacío

3. **CompuTrabajo**: Actualmente no funcional debido a cambios de URL
   - Estado: Esperando re-investigación

---

## Historial de Versiones

| Versión | Fecha | Estado |
|---------|------|--------|
| 2.0.0 | 2026-07-26 | Actual |
| 1.0.0 | 2026-07-26 | Inicial |
