#!/usr/bin/env python3
"""
Test rápido - ejecuta una sola verificación del estado del cable SFP
"""

import sys
import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
project_root = Path(__file__).parent.parent
load_dotenv(project_root / ".env")

# Cargar config
config_file = project_root / "config" / "config.json"
with open(config_file) as f:
    config = json.load(f)

# Cargar variables desde .env
config['router_id'] = os.getenv('ROUTER_ID', config.get('router_id'))
config['interface_name'] = os.getenv('INTERFACE_NAME', config.get('interface_name'))
config['mikrotik_manager_path'] = os.getenv('MIKROTIK_MANAGER_PATH', config.get('mikrotik_manager_path'))

# Agregar el path del MCP al PYTHONPATH
sys.path.insert(0, os.path.join(config['mikrotik_manager_path'], 'mcp-servers/mikrotik/src'))

from mikrotik_tools import MikrotikTools

# Crear instancia de herramientas
tools = MikrotikTools()

print("="*60)
print("🧪 Test de Verificación de Cable SFP")
print("="*60)
print(f"Router: {config['router_id']}")
print(f"Interfaz: {config['interface_name']}")
print("")

try:
    # Verificar estado del cable
    result = tools.check_cable_status(
        config['router_id'],
        config['interface_name']
    )

    print("✅ Verificación exitosa!")
    print("")
    print("📊 Resultado:")
    print(f"  - Estado: {result.get('status', 'unknown')}")
    print(f"  - Velocidad: {result.get('rate', 'unknown')}")
    print(f"  - Full Duplex: {result.get('full_duplex', False)}")
    print(f"  - Auto Negotiation: {result.get('auto_negotiation', 'unknown')}")

    if result.get('resolved_name'):
        print(f"  - Nombre resuelto: {result.get('resolved_name')}")

    print("")
    print("="*60)

    # Determinar si el cable está conectado
    if result.get('status') == 'connected':
        print("✅ Cable CONECTADO - El monitor funcionará correctamente")
    elif result.get('status') in ['disconnected', 'no-link']:
        print("⚠️  Cable DESCONECTADO - El monitor enviará alerta")
    else:
        print("❓ Estado desconocido - Revisar configuración")

    print("="*60)

except Exception as e:
    print(f"❌ Error al verificar estado: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
