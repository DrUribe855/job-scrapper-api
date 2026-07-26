# Comandos del Bot Discord - JobScout

## Descripción General

JobScout es un bot de Discord que permite a los usuarios buscar empleos según sus preferencias. Se conecta a la Job Scraper API y proporciona una interfaz intuitiva para la búsqueda de empleo.

**Nombre de usuario del bot**: JobScout#5616

---

## Comandos

### `/start` - Registrar o Dar la Bienvenida

**Descripción**: Registra nuevos usuarios o da la bienvenida a usuarios existentes.

**Uso**: `/start`

**Respuesta**:
- Nuevos usuarios: Mensaje de bienvenida con confirmación de registro
- Usuarios existentes: Mensaje de bienvenida mostrando preferencias activas

**Ejemplo de Respuesta**:
```
👋 Bienvenido de nuevo, Usuario!

¡Tus preferencias siguen activas!

Comandos Disponibles:
• /start - Registrar o dar la bienvenida
• /set - Configurar preferencias de empleo
• /prefs - Ver tus preferencias
• /delete - Eliminar una preferencia
• /buscar - Buscar empleos ahora
• /help - Mostrar todos los comandos
```

---

### `/set` - Configurar Preferencias de Búsqueda

**Descripción**: Configura preferencias de búsqueda de empleo (keyword, ubicación, portal, salario).

**Uso**:
```
/set keyword=python location=Colombia
/set keyword=laravel location=Buenos Aires
/set keyword=vue portal=linkedin
/set keyword=python location=remote min_salary=50000
```

**Parámetros**:
| Parámetro | Requerido | Descripción | Ejemplo |
|-----------|-----------|-------------|---------|
| `keyword` | No | Palabra clave de búsqueda | `python`, `laravel`, `vue` |
| `location` | No | Ubicación del empleo | `Colombia`, `Buenos Aires`, `remote` |
| `portal` | No | Nombre del portal | `linkedin`, `indeed`, `computrabajo` |
| `min_salary` | No | Salario mínimo | `50000` |

**Notas Importantes**:
- **Case Insensitive**: "LARAVEL" y "laravel" se tratan igual
- **Limitación de Ubicación "remote"**: LinkedIn ignora el filtro "remote". Usa ubicaciones específicas o deja vacío
- **Prevención de Duplicados**: Si existe una preferencia similar, devolverá error 409 Conflict

**Respuesta**:
```
✅ ¡Preferencia Guardada!

Keyword: python
Location: Colombia
Portal: linkedin

💡 Consejo: ¡Usa `/buscar` para buscar empleos con tus nuevas preferencias!
```

---

### `/prefs` - Ver Preferencias Actuales

**Descripción**: Muestra todas las preferencias de búsqueda de empleo activas.

**Uso**: `/prefs`

**Respuesta**: Lista de preferencias activas con sus IDs

**Ejemplo de Respuesta**:
```
📋 Tus Preferencias de Empleo:

1. Keyword: laravel | Ubicación: Colombia | Portal: cualquiera
2. Keyword: vue | Ubicación: remote | Portal: linkedin

Usa `/delete <id>` para eliminar una preferencia.
```

**Nota**: Solo muestra preferencias activas (las eliminadas se borran permanentemente).

---

### `/delete` - Eliminar una Preferencia

**Descripción**: Elimina permanentemente una preferencia de búsqueda.

**Uso**: `/delete <pref_id>`

**Ejemplo**: `/delete 3`

**Parámetros**:
| Parámetro | Requerido | Descripción |
|-----------|-----------|-------------|
| `pref_id` | Sí | El ID de la preferencia a eliminar |

**Importante**: Esto es un **hard delete**. La preferencia se elimina permanentemente de la base de datos.

**Respuesta**:
```
🗑️ Preferencia Eliminada

La preferencia `3` ha sido eliminada.
```

**Encontrar IDs de Preferencias**: Usa `/prefs` para ver tus preferencias y sus IDs.

---

### `/buscar` - Buscar Empleos que Matcheen Preferencias

**Descripción**: Busca empleos que coincidan con tus preferencias configuradas.

**Uso**:
```
/buscar
/buscar page:2
```

**Parámetros**:
| Parámetro | Requerido | Default | Descripción |
|-----------|-----------|---------|-------------|
| `page` | No | 1 | Número de página para paginación |

**Respuesta**:
- Muestra hasta 10 empleos por página
- Display de título del empleo, empresa, ubicación, salario, portal y link de postulación
- Footer muestra total de jobs y pista de navegación

**Ejemplo de Respuesta**:
```
💼 Empleos Encontrados

Se encontraron 11 empleos que matchean tus preferencias:

Python Developer
🏢 CGI
📍 Halifax, Nova Scotia, Canada
💰 No especificado
🌐 linkedin
[Aplicar Aquí](https://linkedin.com/jobs/view/...)

---

Mostrando 10 de 11 empleos | Usa /buscar page:2 para ver más
```

**Cuando No Se Encuentran Empleos**:
```
😕 No Se Encontraron Empleos

Ningún empleo matchea tus preferencias ahora.

💡 ¡Configura preferencias con /set para obtener resultados personalizados!
```

---

### `/help` - Mostrar Todos los Comandos

**Descripción**: Muestra todos los comandos disponibles y sus descripciones.

**Uso**: `/help`

---

## Tipos de Respuesta

### Respuestas Efímeras
Todas las respuestas de comandos son **efímeras** — solo son visibles para el usuario que ejecutó el comando.

### Embeds
Los listados de empleos se muestran en embeds de Discord con:
- Título: Título del empleo
- Descripción: Nombre de empresa, ubicación, salario, portal
- Campos: Detalles adicionales del empleo
- Footer: Info de paginación o tips
- Link: Botón "Aplicar Aquí" linkeando al empleo original

---

## Solución de Problemas

### Error "La aplicación no respondió"

**Causa**: El comando tardó más de 3 segundos en responder.

**Solución**: Esto fue corregido en v2.0.0 usando el patrón `defer()`.

### Error "409 Conflict" en `/set`

**Causa**: Ya existe una preferencia con el mismo keyword, ubicación y portal.

**Solución**:
1. Usa `/prefs` para ver preferencias existentes
2. Usa `/delete <id>` para eliminar la existente
3. Ejecuta `/set` de nuevo

### No Se Encuentran Empleos Despite Tener Preferencias

**Posibles Causas**:
1. **Portal Incorrecto**: Tu preferencia especifica un portal (ej: computrabajo) pero no hay jobs de ese portal
2. **Filtro de Ubicación**: LinkedIn ignora "remote" — prueba una ubicación específica o deja vacío
3. **No Hay Jobs que Matcheen**: La base de datos puede no tener jobs que matcheen tu keyword/ubicación

**Soluciones**:
1. Verifica `/prefs` y asegúrate de tener preferencias configuradas
2. Actualiza preferencia con `/set` usando una ubicación específica como "Colombia"
3. Asegúrate de que el portal no esté restringido (deja portal vacío para buscar en todos)

### Bot No Responde

**Posibles Causas**:
1. El bot no está corriendo
2. El bot fue desconectado

**Solución**: Reinicia el proceso del bot.

---

## Límites de Rate

La API tiene rate limiting habilitado:
- **Por IP**: 120 solicitudes por minuto
- **Autenticado por bot**: Mismo límite

Si alcanzas el rate limit, espera un minuto e intenta de nuevo.

---

## Permisos de Discord Requeridos

El bot requiere los siguientes **Privileged Intents**:
- `SERVER MEMBERS INTENT` - Para funcionalidades relacionadas con miembros
- `MESSAGE CONTENT INTENT` - Para parsing de comandos

Estos deben estar habilitados en el [Discord Developer Portal](https://discord.com/developers/applications).

---

## Diagrama de Flujo

```
Usuario ejecuta /start
        │
        ▼
┌───────────────────┐
│ ¿El usuario existe │
│ en la BD?          │
└───────────────────┘
        │
   Sí   │  No
    ┌───┴───┐
    │       │
    ▼       ▼
┌────────┐ ┌──────────┐
│Bienvenido│ │Registrar│
│de nuevo! │ │nuevo    │
└────────┘ └──────────┘
    │       │
    └───────┘
            │
            ▼
    ┌───────────────┐
    │ Usuario puede: │
    │ /set          │
    │ /prefs        │
    │ /buscar       │
    │ /delete       │
    └───────────────┘
```

---

## Mejoras Futuras

Funcionalidades planificadas (aún no implementadas):

1. **Múltiples Preferencias**: Soporte para múltiples conjuntos de preferencias activas
2. **Alertas de Empleos**: Notificaciones periódicas cuando se encuentran nuevos jobs que matchean
3. **Bookmarks**: Guardar empleos interesantes para después
4. **Seguimiento de Postulaciones**: Registrar a qué empleos te postulaste
5. **Estadísticas**: Mostrar estadísticas y tendencias del mercado laboral
