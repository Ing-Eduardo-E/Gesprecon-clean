#!/usr/bin/env python3
"""
Script de instalación de hooks Claude Code para Gesprecon.
Ejecutar desde la raíz del proyecto Gesprecon:
    python3 instalar_hooks.py
"""

import os
import json
import shutil
import sys
from pathlib import Path

# ── Colores de consola ───────────────────────────────────────────────────────
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):  print(f"{GREEN}  ✅ {msg}{RESET}")
def info(msg): print(f"{CYAN}  ℹ️  {msg}{RESET}")
def warn(msg): print(f"{YELLOW}  ⚠️  {msg}{RESET}")
def err(msg):  print(f"{RED}  ❌ {msg}{RESET}")

# ── Directorio donde está este script (raíz del proyecto) ────────────────────
PROJECT_DIR = Path(__file__).parent.resolve()
SCRIPT_DIR  = PROJECT_DIR  # los JSON están en la misma carpeta

# ── Rutas destino ────────────────────────────────────────────────────────────
GLOBAL_DIR       = Path.home() / ".claude"
GLOBAL_SETTINGS  = GLOBAL_DIR / "settings.json"

PROJECT_CLAUDE   = PROJECT_DIR / ".claude"
PROJECT_SETTINGS = PROJECT_CLAUDE / "settings.json"
PROJECT_LOCAL    = PROJECT_CLAUDE / "settings.local.json"

GITIGNORE        = PROJECT_DIR / ".gitignore"

def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

def merge_hooks(existing: dict, new: dict) -> dict:
    """Fusiona los hooks sin duplicar los ya existentes."""
    existing_hooks = existing.get("hooks", {})
    new_hooks      = new.get("hooks", {})

    for event, matchers in new_hooks.items():
        if event not in existing_hooks:
            existing_hooks[event] = matchers
        else:
            # Agregar sólo los que no están ya (comparando el campo 'command')
            existing_cmds = set()
            for entry in existing_hooks[event]:
                for h in entry.get("hooks", []):
                    existing_cmds.add(h.get("command", ""))
            for entry in matchers:
                for h in entry.get("hooks", []):
                    if h.get("command", "") not in existing_cmds:
                        existing_hooks[event].append(entry)
                        break

    existing["hooks"] = existing_hooks
    return existing

def ensure_gitignore():
    """Asegura que .claude/settings.local.json esté en .gitignore."""
    lines_to_add = [
        ".claude/settings.local.json",
        ".claude/agent_reads.log",
        ".claude/agent_writes.log",
        ".claude/sessions.log",
    ]
    existing = set()
    if GITIGNORE.exists():
        existing = set(GITIGNORE.read_text().splitlines())

    missing = [l for l in lines_to_add if l not in existing]
    if missing:
        with open(GITIGNORE, "a") as f:
            f.write("\n# Claude Code hooks (archivos locales)\n")
            for line in missing:
                f.write(line + "\n")
        ok(f".gitignore actualizado con {len(missing)} entradas")
    else:
        info(".gitignore ya tiene las entradas necesarias")

# ── INSTALACIÓN ──────────────────────────────────────────────────────────────
print()
print(f"{BOLD}{'=' * 55}{RESET}")
print(f"{BOLD}  Instalador de Hooks Claude Code — Gesprecon{RESET}")
print(f"{BOLD}{'=' * 55}{RESET}")
print(f"  Proyecto : {PROJECT_DIR}")
print(f"  Global   : {GLOBAL_DIR}")
print()

# 1. Settings GLOBAL
print(f"{BOLD}[1/3] Hook global (~/.claude/settings.json){RESET}")
src = SCRIPT_DIR / "global_settings.json"
if not src.exists():
    err(f"No se encontró {src}")
    sys.exit(1)

new_data = load_json(src)
if GLOBAL_SETTINGS.exists():
    existing = load_json(GLOBAL_SETTINGS)
    merged   = merge_hooks(existing, new_data)
    write_json(GLOBAL_SETTINGS, merged)
    ok("Fusionado con settings global existente")
else:
    write_json(GLOBAL_SETTINGS, new_data)
    ok("Creado nuevo settings global")

# 2. Settings PROYECTO
print(f"\n{BOLD}[2/3] Hook de proyecto (.claude/settings.json){RESET}")
src = SCRIPT_DIR / "gesprecon_project_settings.json"
if not src.exists():
    err(f"No se encontró {src}")
    sys.exit(1)

new_data = load_json(src)
if PROJECT_SETTINGS.exists():
    existing = load_json(PROJECT_SETTINGS)
    merged   = merge_hooks(existing, new_data)
    write_json(PROJECT_SETTINGS, merged)
    ok("Fusionado con settings de proyecto existente")
else:
    write_json(PROJECT_SETTINGS, new_data)
    ok("Creado nuevo settings de proyecto")

# 3. Settings LOCAL
print(f"\n{BOLD}[3/3] Hook local (.claude/settings.local.json){RESET}")
src = SCRIPT_DIR / "gesprecon_local_settings.json"
if not src.exists():
    err(f"No se encontró {src}")
    sys.exit(1)

new_data = load_json(src)
if PROJECT_LOCAL.exists():
    existing = load_json(PROJECT_LOCAL)
    merged   = merge_hooks(existing, new_data)
    write_json(PROJECT_LOCAL, merged)
    ok("Fusionado con settings local existente")
else:
    write_json(PROJECT_LOCAL, new_data)
    ok("Creado nuevo settings local")

# 4. .gitignore
print(f"\n{BOLD}[+] Actualizando .gitignore{RESET}")
ensure_gitignore()

# 5. Crear .env_personal si no existe
env_personal = Path.home() / ".claude" / ".env_personal"
if not env_personal.exists():
    env_personal.write_text(
        "# Variables de entorno personales para Claude Code\n"
        "# Este archivo NO debe subirse al repositorio\n"
        "#\n"
        "# Ejemplo:\n"
        "# PERPLEXITY_API_KEY=pplx-tu-clave-aqui\n"
    )
    print(f"\n{BOLD}[+] Archivo de variables personales{RESET}")
    ok(f"Creado: {env_personal}")
    warn("Agrega tus claves de API en ese archivo")

# Resumen final
print()
print(f"{BOLD}{'=' * 55}{RESET}")
print(f"{BOLD}{GREEN}  ✅ Instalación completada{RESET}")
print(f"{BOLD}{'=' * 55}{RESET}")
print()
print("  Archivos creados/actualizados:")
print(f"    {GLOBAL_SETTINGS}")
print(f"    {PROJECT_SETTINGS}")
print(f"    {PROJECT_LOCAL}")
print()
print("  Próximos pasos:")
print("  1. Agrega tus API keys en:")
print(f"     ~/.claude/.env_personal")
print("  2. Abre Claude Code y ejecuta /hooks para verificar")
print("  3. Commitea .claude/settings.json al repositorio")
print(f"     (NO commitees settings.local.json)")
print()
