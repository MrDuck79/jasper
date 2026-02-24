# LinkedIn Sales Navigator Outreach — Powered by Claude AI

Herramienta para personalizar mensajes de LinkedIn uno a uno usando Claude AI.
Exportas tus contactos de Sales Navigator como CSV, defines tu mensaje base,
y Claude genera una versión personalizada para cada persona.

---

## Instalación

```bash
cd linkedin_outreach
pip install -r requirements.txt
export ANTHROPIC_API_KEY="tu-api-key"  # Obtén tu clave en console.anthropic.com
```

---

## Paso a Paso

### 1. Exporta tus contactos de Sales Navigator

En LinkedIn Sales Navigator:
1. Ve a tu lista de prospectos o búsqueda guardada
2. Selecciona los contactos → **Exportar** → CSV
3. Guarda el archivo como `contacts.csv`

El CSV debe tener columnas como:
`First Name, Last Name, Title, Company, LinkedIn URL, Location, Industry`

### 2. Configura tu información

Edita `config.json`:

```json
{
  "your_name": "Juan Pérez",
  "your_company": "Mi Empresa SaaS",
  "your_role": "Head of Sales",
  "context": "Ayudamos a equipos de ventas B2B a cerrar más deals con IA",
  "base_message": "Hola {first_name}, vi tu trabajo en {company} y me parece muy relevante lo que hacen en {industry}. En Mi Empresa SaaS ayudamos a empresas similares a aumentar su tasa de cierre un 30%. ¿Tienes 15 minutos para explorar si podemos ayudarte?",
  "delay_between_requests": 1.0,
  "language": "es"
}
```

**Opciones de idioma:** `"es"` (español), `"en"` (inglés), `"pt"` (portugués)

### 3. Ejecuta el script

```bash
# Usar tu CSV exportado
python linkedin_outreach.py tu_archivo.csv

# Probar con el CSV de muestra incluido
python linkedin_outreach.py
```

### 4. Revisa y envía los mensajes

Los mensajes personalizados se guardan en `output/messages_YYYYMMDD_HHMMSS.csv`.

Cada fila tiene todos los datos del contacto + la columna `personalized_message` lista para copiar.

---

## Ejemplo de Output

**Mensaje base:**
> Hola, vi tu perfil y me llamó la atención tu experiencia. ¿Tienes 15 minutos para una llamada?

**Mensaje personalizado por Claude para María García (Directora de Marketing, TechSoluciones):**
> Hola María, tu trabajo liderando marketing en TechSoluciones es justo el tipo de caso donde nuestra solución tiene más impacto — equipos que ya tienen la visión estratégica pero buscan ejecutar más rápido. ¿Tienes 15 minutos esta semana?

---

## ¿Cómo enviar los mensajes?

### Opción A — Manual (recomendado, 100% seguro)
Copia cada mensaje del CSV y pégalo directamente en LinkedIn Sales Navigator.
Puedes procesar 20-40 contactos al día cómodamente.

### Opción B — LinkedIn Sales Navigator API (enterprise)
Si tu organización tiene acceso a la [LinkedIn Sales Navigator API](https://learn.microsoft.com/linkedin/sales/inmail/send-inmails),
puedes extender este script para enviar InMails via API.

> **⚠️ Importante:** La automatización del navegador con Selenium/Puppeteer
> viola los Términos de Servicio de LinkedIn y puede resultar en la suspensión
> de tu cuenta. Usa siempre la API oficial o envío manual.

---

## Estructura de archivos

```
linkedin_outreach/
├── linkedin_outreach.py   # Script principal
├── config.json            # Tu configuración y mensaje base
├── sample_contacts.csv    # CSV de muestra para probar
├── requirements.txt       # Dependencias Python
└── output/                # Mensajes generados (se crea automáticamente)
    └── messages_*.csv
```

---

## Variables en el mensaje base

Puedes usar estas variables en tu `base_message` (Claude las reemplaza inteligentemente):

| Variable | Descripción |
|----------|-------------|
| `{first_name}` | Nombre del contacto |
| `{last_name}` | Apellido |
| `{title}` | Cargo |
| `{company}` | Empresa |
| `{industry}` | Industria |
| `{location}` | Ubicación |

Claude también usa toda la información del CSV para enriquecer la personalización
aunque no uses variables explícitas en el mensaje base.
