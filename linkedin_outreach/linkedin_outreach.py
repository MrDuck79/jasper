#!/usr/bin/env python3
"""
LinkedIn Sales Navigator Outreach Tool
=======================================
Usa Claude AI para personalizar mensajes para cada contacto de Sales Navigator.

Flujo de uso:
1. Exporta tus contactos de LinkedIn Sales Navigator como CSV
2. Configura tu mensaje base y tu información en config.json
3. Ejecuta este script: python linkedin_outreach.py
4. Revisa los mensajes personalizados en output/messages.csv
5. Envía los mensajes manualmente o via LinkedIn API (requiere acceso enterprise)
"""

import anthropic
import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional


CONFIG_FILE = Path(__file__).parent / "config.json"
OUTPUT_DIR = Path(__file__).parent / "output"
DEFAULT_CONFIG = {
    "your_name": "Tu Nombre",
    "your_company": "Tu Empresa",
    "your_role": "Tu Cargo",
    "context": "",
    "base_message": (
        "Hola {first_name}, vi tu perfil y me pareció muy interesante tu experiencia "
        "en {company}. Estoy explorando cómo podemos ayudar a empresas como la tuya a "
        "mejorar sus resultados. ¿Tendrías 15 minutos esta semana para una llamada rápida?"
    ),
    "delay_between_requests": 1.0,
    "language": "es"
}


def load_config() -> dict:
    """Carga la configuración desde config.json o crea una por defecto."""
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False))
        print(f"[INFO] Configuración creada en: {CONFIG_FILE}")
        print("[INFO] Edita config.json con tu información antes de continuar.\n")
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def load_contacts(csv_path: str) -> list[dict]:
    """
    Carga contactos desde un CSV exportado de LinkedIn Sales Navigator.

    Columnas esperadas (Sales Navigator Export):
    - First Name / Nombre
    - Last Name / Apellido
    - Title / Cargo
    - Company / Empresa
    - LinkedIn URL
    - Email (si está disponible)
    - Location / Ubicación
    - Notes / Notas (opcional)
    """
    contacts = []
    try:
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, 1):
                # Normalizar nombres de columnas (Sales Navigator usa inglés o español)
                normalized = {}
                for key, val in row.items():
                    clean_key = key.strip().lower().replace(" ", "_")
                    normalized[clean_key] = (val or "").strip()
                contacts.append(normalized)
        print(f"[OK] {len(contacts)} contactos cargados desde {csv_path}")
    except FileNotFoundError:
        print(f"[ERROR] No se encontró el archivo: {csv_path}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Error leyendo CSV: {e}")
        sys.exit(1)
    return contacts


def extract_contact_fields(contact: dict) -> dict:
    """
    Extrae y normaliza los campos clave de un contacto,
    manejando los diferentes nombres de columnas de Sales Navigator.
    """
    # Mapeo de posibles nombres de columna → campo normalizado
    field_map = {
        "first_name": ["first_name", "nombre", "first", "given_name"],
        "last_name": ["last_name", "apellido", "last", "family_name", "surname"],
        "full_name": ["full_name", "name", "nombre_completo"],
        "title": ["title", "cargo", "job_title", "position", "role"],
        "company": ["company", "empresa", "company_name", "organization", "account"],
        "linkedin_url": ["linkedin_url", "profile_url", "linkedin", "url"],
        "email": ["email", "email_address", "correo"],
        "location": ["location", "ubicación", "city", "ciudad", "geography"],
        "industry": ["industry", "industria", "sector"],
        "notes": ["notes", "notas", "memo", "comments"],
    }

    result = {}
    for field, aliases in field_map.items():
        for alias in aliases:
            if alias in contact and contact[alias]:
                result[field] = contact[alias]
                break
        if field not in result:
            result[field] = ""

    # Si no tenemos first_name pero sí full_name, separar
    if not result["first_name"] and result["full_name"]:
        parts = result["full_name"].split(" ", 1)
        result["first_name"] = parts[0]
        result["last_name"] = parts[1] if len(parts) > 1 else ""

    return result


def personalize_message(
    client: anthropic.Anthropic,
    contact: dict,
    config: dict,
) -> str:
    """
    Usa Claude AI para personalizar el mensaje base para un contacto específico.
    """
    fields = extract_contact_fields(contact)

    # Construir descripción del contacto
    contact_lines = []
    if fields["first_name"]:
        contact_lines.append(f"- Nombre: {fields['first_name']} {fields['last_name']}".strip())
    if fields["title"]:
        contact_lines.append(f"- Cargo: {fields['title']}")
    if fields["company"]:
        contact_lines.append(f"- Empresa: {fields['company']}")
    if fields["location"]:
        contact_lines.append(f"- Ubicación: {fields['location']}")
    if fields["industry"]:
        contact_lines.append(f"- Industria: {fields['industry']}")
    if fields["notes"]:
        contact_lines.append(f"- Notas sobre el contacto: {fields['notes']}")

    contact_description = "\n".join(contact_lines) if contact_lines else "Sin información adicional"

    lang_instruction = {
        "es": "Escribe el mensaje en español.",
        "en": "Write the message in English.",
        "pt": "Escreva a mensagem em português.",
    }.get(config.get("language", "es"), "Escribe el mensaje en español.")

    prompt = f"""Eres un experto en ventas B2B que escribe mensajes de LinkedIn altamente personalizados y efectivos.

INFORMACIÓN DEL REMITENTE:
- Nombre: {config['your_name']}
- Empresa: {config['your_company']}
- Cargo: {config.get('your_role', '')}
{f"- Contexto adicional: {config['context']}" if config.get('context') else ''}

INFORMACIÓN DEL DESTINATARIO:
{contact_description}

MENSAJE BASE (mantén la esencia pero personaliza):
{config['base_message']}

INSTRUCCIONES:
1. Personaliza el mensaje usando la información específica del contacto (cargo, empresa, industria).
2. Mantén el tono profesional pero cercano, como si lo conocieras de contexto.
3. Referencia algo específico de su perfil (empresa, rol, industria) que muestre que investigaste.
4. Conserva la propuesta de valor y el call-to-action del mensaje base.
5. Mantén una longitud similar al mensaje base (máximo 300 caracteres para LinkedIn InMail corto).
6. NO uses frases genéricas como "espero que este mensaje te encuentre bien".
7. NO menciones que es un mensaje automatizado o generado por IA.
8. {lang_instruction}

RESPONDE ÚNICAMENTE CON EL MENSAJE PERSONALIZADO, sin explicaciones ni comentarios adicionales:"""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": prompt}],
    )

    # El contenido puede incluir bloques de thinking (ignorar) y text
    for block in response.content:
        if block.type == "text":
            return block.text.strip()

    return response.content[-1].text.strip()


def save_results(contacts_with_messages: list[dict], output_path: Path) -> None:
    """Guarda los mensajes personalizados en un CSV para revisión."""
    if not contacts_with_messages:
        return

    fieldnames = list(contacts_with_messages[0].keys())
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(contacts_with_messages)

    print(f"\n[OK] Resultados guardados en: {output_path}")


def print_progress(current: int, total: int, contact_name: str) -> None:
    """Muestra el progreso en la terminal."""
    bar_len = 30
    filled = int(bar_len * current / total)
    bar = "█" * filled + "░" * (bar_len - filled)
    print(f"\r[{bar}] {current}/{total} — {contact_name[:40]:<40}", end="", flush=True)


def run_interactive_setup() -> tuple[str, dict]:
    """Modo interactivo para configurar el outreach si no hay config.json."""
    print("\n=== LinkedIn Sales Navigator Outreach con Claude AI ===\n")
    config = load_config()

    # Pedir archivo CSV
    csv_path = input("Ruta del CSV de contactos (Sales Navigator Export): ").strip()
    if not csv_path:
        csv_path = str(Path(__file__).parent / "sample_contacts.csv")
        print(f"  → Usando muestra: {csv_path}")

    return csv_path, config


def main():
    print("\n╔══════════════════════════════════════════════════╗")
    print("║  LinkedIn Outreach Tool — Powered by Claude AI  ║")
    print("╚══════════════════════════════════════════════════╝\n")

    # Verificar API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("[ERROR] Falta la variable de entorno ANTHROPIC_API_KEY")
        print("  Ejecuta: export ANTHROPIC_API_KEY='tu-api-key'")
        sys.exit(1)

    # Cargar configuración
    config = load_config()

    # Determinar archivo CSV
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    else:
        csv_path = str(Path(__file__).parent / "sample_contacts.csv")
        print(f"[INFO] Uso: python linkedin_outreach.py <ruta_contactos.csv>")
        print(f"[INFO] Usando archivo de muestra: {csv_path}\n")

    # Cargar contactos
    contacts = load_contacts(csv_path)
    if not contacts:
        print("[ERROR] No se encontraron contactos en el CSV.")
        sys.exit(1)

    # Crear directorio de salida
    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"messages_{timestamp}.csv"

    # Mostrar resumen
    print(f"\n[CONFIG] Remitente: {config['your_name']} ({config['your_company']})")
    print(f"[CONFIG] Contactos a procesar: {len(contacts)}")
    print(f"[CONFIG] Modelo: claude-opus-4-6")
    print(f"[CONFIG] Idioma: {config.get('language', 'es')}")
    print(f"\n[MENSAJE BASE]:\n{config['base_message']}\n")
    print("─" * 55)

    confirm = input(f"\n¿Procesar {len(contacts)} contactos? [s/N]: ").strip().lower()
    if confirm not in ("s", "si", "sí", "y", "yes"):
        print("Cancelado.")
        sys.exit(0)

    print("\n[INICIANDO] Personalizando mensajes con Claude AI...\n")

    client = anthropic.Anthropic(api_key=api_key)
    results = []
    errors = []
    delay = config.get("delay_between_requests", 1.0)

    for i, contact in enumerate(contacts, 1):
        fields = extract_contact_fields(contact)
        display_name = f"{fields['first_name']} {fields['last_name']}".strip() or f"Contacto {i}"
        company = fields.get("company", "")
        if company:
            display_name += f" ({company})"

        print_progress(i, len(contacts), display_name)

        try:
            personalized = personalize_message(client, contact, config)

            result = {**contact, "personalized_message": personalized, "status": "ok", "error": ""}
            results.append(result)

        except anthropic.RateLimitError:
            print(f"\n[AVISO] Rate limit alcanzado. Esperando 30s...")
            time.sleep(30)
            # Reintentar una vez
            try:
                personalized = personalize_message(client, contact, config)
                result = {**contact, "personalized_message": personalized, "status": "ok", "error": ""}
                results.append(result)
            except Exception as retry_err:
                errors.append({"contact": display_name, "error": str(retry_err)})
                result = {**contact, "personalized_message": "", "status": "error", "error": str(retry_err)}
                results.append(result)

        except Exception as e:
            errors.append({"contact": display_name, "error": str(e)})
            result = {**contact, "personalized_message": "", "status": "error", "error": str(e)}
            results.append(result)

        if i < len(contacts):
            time.sleep(delay)

    print(f"\n\n{'─' * 55}")
    print(f"[COMPLETADO] {len(results) - len(errors)}/{len(contacts)} mensajes generados")

    if errors:
        print(f"[ERRORES] {len(errors)} contactos fallaron:")
        for err in errors:
            print(f"  - {err['contact']}: {err['error']}")

    # Guardar resultados
    save_results(results, output_path)

    # Mostrar preview de los primeros 3 mensajes
    successful = [r for r in results if r.get("status") == "ok"]
    if successful:
        print(f"\n{'─' * 55}")
        print("PREVIEW (primeros mensajes):")
        for r in successful[:3]:
            fields = extract_contact_fields(r)
            name = f"{fields['first_name']} {fields['last_name']}".strip()
            print(f"\n→ Para {name} ({fields.get('company', '')}):")
            print(f"  {r['personalized_message'][:200]}...")

    print(f"\n[LISTO] Revisa todos los mensajes en: {output_path}")
    print("\n⚠️  IMPORTANTE: Envía los mensajes manualmente desde LinkedIn o via")
    print("   LinkedIn Sales Navigator API (requiere acceso enterprise).")
    print("   La automatización directa del navegador viola los Términos de Servicio de LinkedIn.\n")


if __name__ == "__main__":
    main()
