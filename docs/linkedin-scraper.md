# Scraper de LinkedIn - Documentación Técnica

## Descripción General

El scraper de LinkedIn extrae ofertas de empleo de las páginas públicas de búsqueda dejobs de LinkedIn. Usa técnicas de web scraping con BeautifulSoup para parsear contenido HTML.

**Estado**: ✅ Funcionando (al 26-07-2026)

**Limitaciones**:
- LinkedIn puede bloquear el scraping después de muchas solicitudes
- El filtro de ubicación "remote" es ignorado por LinkedIn
- Los Job IDs se generan desde hashes de URL (no hay IDs nativos)

---

## Arquitectura

### Estructura de Clases

```
BaseScraper (abstracta)
    │
    └── LinkedInScraper
            ├── get_search_url()
            ├── get_total_pages()
            ├── parse_page_jobs()
            ├── _parse_linkedin_card()
            └── fetch() (heredado)
```

### Archivos Clave

| Archivo | Propósito |
|---------|-----------|
| `scraper/linkedin.py` | Implementación principal del scraper |
| `scraper/base.py` | Clase base con utilidades HTTP y logging |
| `scraper/db.py` | Operaciones de base de datos (upsert jobs) |

---

## Estructura de URLs

### Formato de URL de Búsqueda

```
https://www.linkedin.com/jobs/search?keywords={keyword}&location={location}&start={offset}
```

**Parámetros**:
- `keywords`: Palabra clave de búsqueda (URL encoded)
- `location`: Ubicación geográfica (URL encoded)
- `start`: Offset de paginación (0, 25, 50, ...)

**Ejemplos**:
```
https://www.linkedin.com/jobs/search?keywords=python&location=Colombia&start=0
https://www.linkedin.com/jobs/search?keywords=laravel&start=0
```

### Paginación

- LinkedIn muestra aproximadamente 25 empleos por página
- La paginación usa parámetro `start` (0-indexed)
- Páginas máximas recomendadas: 5-10 para evitar bloqueos

---

## Selectores HTML (Actualizado 26-07-2026)

LinkedIn cambia periódicamente su estructura HTML. Los selectores actuales que funcionan están documentados abajo.

### Detección de Cards de Jobs

**Selector**: `div.job-search-card` o `div.base-search-card`

```python
job_cards = soup.find_all(
    "div",
    class_=lambda x: x and "job-search-card" in x
)
```

**Clases Encontradas**:
- `job-search-card`
- `base-search-card`
- `base-card--link`

### Extracción de Título

**Selector**: `a.base-card__full-link` o `a[href*="/jobs/view/"]`

```python
title_elem = card.find(
    "a",
    class_=lambda x: x and "base-card__full-link" in x
)
if not title_elem:
    title_elem = card.find("a", href=lambda x: x and "/jobs/view/" in str(x))
```

**Resultado**: Devuelve el texto del título del empleo.

### Extracción de Empresa

**Selector**: `a.hidden-nested-link`

```python
company_elem = card.find(
    "a",
    class_=lambda x: x and "hidden-nested-link" in x
)
company = company_elem.get_text(strip=True) if company_elem else None
```

### Extracción de Ubicación

**Selector**: `span.job-search-card__location`

```python
location_elem = card.find(
    "span",
    class_=lambda x: x and "job-search-card__location" in x
)
```

**Nota**: La ubicación es sensible a mayúsculas/minúsculas. LinkedIn puede cambiar esto.

### Extracción de Fecha de Publicación

**Selector**: Elemento `time` con atributo `datetime`

```python
posted_elem = card.find("time")
if posted_elem and posted_elem.get("datetime"):
    published_at = datetime.fromisoformat(posted_elem["datetime"].replace("Z", "+00:00"))
```

### Extracción de URL del Job

La URL del job está en el atributo `href` del link del título:

```python
href = title_elem.get("href")  # ej: https://www.linkedin.com/jobs/view/python-developer-123456789
```

---

## Generación de Job ID

### Problema

LinkedIn ya no provee un atributo numérico `data-job-id` en las cards de jobs. El selector antiguo `card.get("data-job-id")` devuelve `None`.

### Solución: Hash MD5 del URL

```python
import hashlib

# Extraer del slug URL
match = re.search(r"/jobs/view/([^?#]+)", href)
if match:
    slug = match.group(1)[:40]
    job_id = hashlib.md5(href.encode()).hexdigest()[:16]
```

**Prefijo**: `linkedin_` para evitar colisiones con otros portales

**Ejemplo**:
```
URL: https://www.linkedin.com/jobs/view/python-backend-at-capgemini-4441605706
ID Generado: linkedin_faa66c1856fd6f36
```

### ¿Por Qué Hash en Vez de Slug?

- Los slugs pueden ser muy largos (50+ caracteres)
- Algunos slugs contienen caracteres especiales
- El hash provee IDs consistentes de 16 caracteres
- El hash es determinístico (misma URL = mismo ID)

---

## Rate Limiting y Anti-Detección

### Rotación de User-Agent

El scraper base rota los User-Agents en cada solicitud:

```python
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0",
]
```

### Delay Entre Solicitudes

```python
time.sleep(delay + random.uniform(0.5, 1.5))
```

Delay por defecto: 1.0 segundo + random 0.5-1.5 segundos.

### Estrategia de Reintentos

```python
retry_strategy = Retry(
    total=3,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
)
```

---

## Problemas y Limitaciones Conocidas

### 1. Ubicación "remote" Ignorada

**Problema**: LinkedIn ignora el parámetro de ubicación "remote" y devuelve jobs de todas las ubicaciones.

**Impacto**: No se pueden filtrar jobs solo para trabajo remoto en LinkedIn.

**Workaround**:
- No pasar parámetro de ubicación al buscar jobs remotos
- O filtrar del lado del cliente después del scraping (no implementado)

### 2. Selector Rot de LinkedIn

**Problema**: LinkedIn cambia periódicamente su estructura HTML.

**Impacto**: Los selectores pueden dejar de funcionar sin aviso.

**Mitigación**:
- Monitorear logs del scraper por warnings "0 jobs scraped"
- Verificar regularmente selectores contra HTML real
- Considerar usar la API oficial de LinkedIn (pagada) para producción

### 3. Anti-Detección de Bot

**Problema**: LinkedIn puede bloquear IP después de muchas solicitudes.

**Mitigación**:
- Usar rotación de proxies (configurar variable de entorno `PROXY_LIST`)
- Reducir frecuencia de solicitudes
- Agregar delays más largos entre páginas

### 4. Muro de Login

**Problema**: A veces LinkedIn muestra un prompt de login en vez de resultados de jobs.

**Detección**: Verificar si el título de página contiene "Sign In" o "iniciar sesión".

**Mitigación**: Esperar y reintentar, o usar diferente IP/proxy.

---

## Ejecutar el Scraper

### Línea de Comandos

```bash
# Scraper todos los portales
python run.py --portal=all

# Scraper solo LinkedIn
python run.py --portal=linkedin

# Keyword y ubicación custom
python run.py --portal=linkedin --keyword=python --location=Colombia --max-pages=5

# Sin ubicación (cualquier lugar)
python run.py --portal=linkedin --keyword=laravel --max-pages=3
```

### Variables de Entorno

| Variable | Descripción | Default |
|----------|-------------|---------|
| `DB_HOST` | Host MySQL | 127.0.0.1 |
| `DB_PORT` | Puerto MySQL | 3306 |
| `DB_NAME` | Nombre base de datos | job_scraper |
| `DB_USER` | Usuario base de datos | root |
| `DB_PASS` | Contraseña base de datos | (vacío) |
| `LOG_LEVEL` | Nivel de logging | INFO |
| `PROXY_LIST` | URLs de proxies separadas por coma | (ninguna) |

### Uso Programático

```python
from scraper.linkedin import LinkedInScraper

scraper = LinkedInScraper()
result = scraper.run(
    keyword="python",
    location="Colombia",
    max_pages=5
)
print(f"Nuevos jobs: {result['jobs_new']}")
print(f"Omitidos: {result['jobs_skipped']}")
scraper.close()
```

---

## Formato de Salida

### Valor de Retorno

```python
{
    "portal": "linkedin",
    "status": "success",
    "jobs_scraped": 125,
    "jobs_new": 45,
    "jobs_skipped": 80,
    "duration": 45.23
}
```

### Schema de Base de Datos (tabla jobs)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INT AUTO_INCREMENT | Primary key |
| `portal_id` | INT | FK a portals (1=LinkedIn) |
| `external_id` | VARCHAR(255) | ID hash de LinkedIn |
| `title` | VARCHAR(500) | Título del empleo |
| `company` | VARCHAR(255) | Nombre de empresa |
| `location` | VARCHAR(255) | Ubicación del empleo |
| `salary` | VARCHAR(255) | Salario (si está disponible) |
| `description` | TEXT | Descripción del empleo |
| `url` | TEXT | Link al posting del empleo |
| `published_at` | TIMESTAMP | Cuándo fue publicado el empleo |
| `scraped_at` | TIMESTAMP | Cuándo fue scrapeado el empleo |

---

## Mejoras Futuras

1. **Recuperación Dinámica de Job ID**: Si LinkedIn restaura los Job IDs nativos, volver al selector `data-job-id`
2. **Scraping de Descripciones**: Navegar a páginas individuales de jobs para obtener descripciones completas
3. **Parsing de Salarios**: Extraer información de salario cuando esté disponible
4. **Logo de Empresa**: Descargar y guardar logos de empresas
5. **Pool de Proxies**: Implementar rotación automática de proxies con health checks

---

## Registro de Cambios de Selectores

| Fecha | Selector | Antes | Después | Razón |
|-------|----------|-------|---------|-------|
| 26-07-2026 | Job Card | `job-card-container` | `job-search-card` | LinkedIn redesignó UI |
| 26-07-2026 | Título | `job-card-list__title` | `base-card__full-link` | Nuevo nombre de clase |
| 26-07-2026 | Empresa | `company-name` | `hidden-nested-link` | Nuevo nombre de clase |
| 26-07-2026 | Ubicación | `job-card-container__metadata-item` | `job-search-card__location` | Nuevo nombre de clase |
| 26-07-2026 | Job ID | `data-job-id` | Hash URL (MD5) | Atributo removido |

---

## Testing

### Test Manual

```python
python -c "
from scraper.linkedin import LinkedInScraper
scraper = LinkedInScraper()
html = scraper.fetch(scraper.get_search_url('python', 'Colombia', 1))
jobs = scraper.parse_page_jobs(html)
print(f'Encontrados {len(jobs)} jobs')
scraper.close()
"
```

### Salida Esperada

```
Encontrados 57 jobs
```

Si devuelve 0 jobs: Revisar logs por errores de selectores o bloques anti-bot.
