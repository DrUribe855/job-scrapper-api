# Job Scraper API

Sistema agregador de empleos que extrae ofertas de LinkedIn, Indeed y CompuTrabajo, con interfaz a través de un bot de Discord para buscar y gestionar preferencias de empleo.

**Estado**: Funcionando (scraper de LinkedIn operativo, CompuTrabajo pendiente)

---

## Descripción General del Sistema

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  LinkedIn       │     │  Indeed         │     │  CompuTrabajo   │
│  (scraper)      │     │  (scraper)      │     │  (roto)        │
│  ✅ Operativo    │     │  ⚠️ Puede estar  │     │  ❌ URL cambió  │
│                 │     │  bloqueado       │     │                 │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                        │                        │
         ▼                        ▼                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Base de Datos MySQL                          │
│  ┌─────────┐  ┌─────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │Portales │  │ Empleos │  │   Usuarios   │  │ Preferencias│  │
│  └─────────┘  └─────────┘  └──────────────┘  └─────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Laravel                                  │
│  GET /api/jobs                                                    │
│  GET /api/users/{provider}/{id}/matches                           │
│  POST /api/users/{provider}/{id}/preferences                      │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Bot de Discord (JobScout)                        │
│  /start  /set  /prefs  /delete  /buscar  /help                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Funcionalidades

### Funcionalidades Principales

1. **Scraping Multi-Portal**
   - LinkedIn: ✅ Funcionando
   - Indeed: ⚠️ Puede estar bloqueado por 403
   - CompuTrabajo: ❌ No funciona (URL cambió)

2. **Preferencias de Usuario**
   - Guardar keyword, ubicación, portal y salario
   - Búsqueda sin distinción de mayúsculas/minúsculas
   - Múltiples preferencias por usuario

3. **Interfaz de Bot Discord**
   - `/start` - Registrar o dar la bienvenida
   - `/set` - Configurar preferencias de búsqueda
   - `/prefs` - Ver preferencias actuales
   - `/delete` - Eliminar una preferencia
   - `/buscar` - Buscar empleos según preferencias
   - `/help` - Mostrar todos los comandos

4. **Programación Automatizada**
   - Scraper configurado para ejecutarse periódicamente
   - Notificaciones al admin cuando termina el scraping

### Características Técnicas

- Rate limiting (120 solicitudes/minuto)
- Rotación de User-Agent para scraping
- Reintentos con backoff exponencial
- Deduplicación de empleos por portal + external_id
- Búsqueda case-insensitive

---

## Estructura del Proyecto

```
job-scraper-api/
├── api/                          # API Laravel
│   ├── app/
│   │   ├── Http/
│   │   │   ├── Controllers/Api/  # Controladores API
│   │   │   ├── Middleware/       # BotAuth, RateLimit
│   │   │   └── Resources/        # Recursos API
│   │   └── Models/               # Modelos Eloquent
│   ├── database/
│   │   └── migrations/           # Migraciones
│   ├── routes/
│   │   └── api.php               # Rutas API
│   ├── storage/
│   │   └── logs/                 # Logs Laravel
│   └── .env                      # Configuración
├── bots/                         # Bot Discord
│   ├── discord_bot.py            # Código principal
│   ├── api_client.py             # Cliente API
│   └── admin_discord.py          # Bot admin
├── scraper/                      # Scrapers Python
│   ├── linkedin.py               # Scraper LinkedIn
│   ├── indeed.py                 # Scraper Indeed
│   ├── computrabajo.py           # Scraper CompuTrabajo
│   ├── base.py                  # Clase base
│   ├── db.py                    # Operaciones BD
│   └── scheduler.py              # Programación
├── database/                     # Migraciones SQL
│   └── migrations/
├── tests/                       # Tests Python
├── docs/                        # Documentación
│   ├── discord-commands.md
│   ├── linkedin-scraper.md
│   └── api-endpoints.md
├── run.py                       # Punto de entrada CLI
├── CHANGELOG.md                 # Historial de cambios
└── README.md                    # Este archivo
```

---

## Inicio Rápido

### Requisitos Previos

- **Python 3.12+** - Para scraper y bots
- **PHP 8.1+** - Para API Laravel
- **MySQL** - Vía XAMPP o standalone
- **Composer** - Para dependencias Laravel
- **Token de Bot Discord** - Del Portal de Desarrolladores Discord

### 1. Configurar Base de Datos

```bash
# Crear base de datos
mysql -u root -e "CREATE DATABASE IF NOT EXISTS job_scraper"

# Ejecutar migraciones
cd api
php artisan migrate
php artisan db:seed --class=PortalSeeder
```

### 2. Configurar Variables de Entorno

```bash
# API environment
cd api
cp .env.example .env
# Editar .env con tu configuración

# Bot environment
cd bots
cp .env.example .env
# Agregar tu Discord bot token
```

### 3. Iniciar Servicios

```bash
# Iniciar API Laravel
cd api
php artisan serve

# Iniciar bot Discord (en otra terminal)
cd bots
python -m discord_bot
```

### 4. Ejecutar Scraper

```bash
# Scraper todos los portales
python run.py --portal=all

# Scraper portal específico
python run.py --portal=linkedin --keyword=python --location=Colombia --max-pages=5
```

---

## Configuración

### Variables de Entorno

#### API (.env)

```env
APP_NAME=JobScraperAPI
APP_ENV=local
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

#### Bot Discord (.env)

```env
DISCORD_BOT_TOKEN=tu_token_de_bot_aqui
API_BASE_URL=http://localhost:8000/api
```

#### Scraper (.env)

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=job_scraper
DB_USER=root
DB_PASS=
LOG_LEVEL=INFO
```

### Configuración del Bot Discord

1. Ve a [Discord Developer Portal](https://discord.com/developers/applications)
2. Crea una nueva aplicación
3. Agrega un Bot a la aplicación
4. Habilita **Privileged Intents**:
   - `SERVER MEMBERS INTENT`
   - `MESSAGE CONTENT INTENT`
5. Copia el token del bot a tu archivo `.env`
6. Genera un link de invitación con los permisos apropiados

---

## Guía de Uso

### Para Buscadores de Empleo

1. **Iniciar el Bot**
   ```
   /start
   ```

2. **Configurar Preferencias**
   ```
   /set keyword=python location=Colombia
   ```

3. **Buscar Empleos**
   ```
   /buscar
   ```

4. **Ver Preferencias**
   ```
   /prefs
   ```

5. **Eliminar una Preferencia**
   ```
   /delete 1
   ```

### Para Administradores

#### Ejecutar Scraper Manual

```bash
# Todos los portales
python run.py --portal=all

# Portal específico
python run.py --portal=linkedin --keyword=laravel --max-pages=5
```

#### Ver Logs

```bash
# Logs Laravel
tail -f api/storage/logs/laravel.log

# Salida del scraper
python run.py --portal=linkedin --keyword=python --max-pages=1
```

---

## Solución de Problemas

### Error "La aplicación no respondió"

Esto fue corregido en v2.0.0. Si persiste, reinicia el bot Discord.

### No Encontré Empleos

1. **Verifica preferencias**: `/prefs`
2. **Verifica jobs en BD**: `SELECT COUNT(*) FROM jobs;`
3. **Verifica ubicación**: LinkedIn ignora "remote" - usa ubicaciones específicas

### Scraper Devuelve 0 Jobs

1. **Verifica selectores**: LinkedIn puede haber cambiado el HTML
2. **Verifica rate limiting**: Demasiadas solicitudes pueden estar bloqueadas
3. **Verifica proxy**: Considera usar proxies para producción

### API Devuelve 404

1. **Usuario no registrado**: Ejecuta `/start` primero
2. **Verifica header**: Asegúrate que el header `X-Discord-Id` esté configurado

### Error de Conexión a Base de Datos

1. **XAMPP corriendo**: Asegúrate que el servicio MySQL esté iniciado
2. **Credenciales**: Verifica DB_HOST, DB_USER, DB_PASS en .env
3. **Base de datos existe**: `SHOW DATABASES LIKE 'job_scraper';`

---

## Limitaciones Conocidas

1. **Filtro "remote" en LinkedIn**: LinkedIn ignora el parámetro de ubicación "remote"
2. **CompuTrabajo**: La URL del portal cambió, el scraper no funciona
3. **Rate limits**: Demasiadas solicitudes pueden triggers bloques
4. **Descripciones de empleo**: No se extraen (solo título, empresa, ubicación, URL)

---

## Desarrollo

### Ejecutar Tests

```bash
# Tests Python
cd job-scraper-api
python -m pytest tests/

# Tests Laravel
cd api
php artisan test
```

### Estilo de Código

- **PHP**: Laravel Pint (PSR-12)
- **Python**: Black formatter

### Agregar Nuevos Portales

1. Crear nueva clase scraper en `scraper/`
2. Extender `BaseScraper`
3. Implementar métodos requeridos
4. Registrar en `run.py` SCRAPERS dict
5. Agregar portal a BD: `INSERT INTO portals (name, base_url) VALUES ('nuevoportal', 'https://nuevoportal.com');`

---

## Licencia

Este proyecto es para fines educativos.

---

## Créditos

- **Arquitectura**: Guía de Desarrollador Senior
- **Nombre del Bot**: JobScout
- **Discord**: JobScout#5616
