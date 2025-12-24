#!/usr/bin/env python3
"""
Script de prueba para verificar el envío de mensajes de WhatsApp
"""

import os
import json
import requests
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Cargar variables de entorno
project_root = Path(__file__).parent.parent
load_dotenv(project_root / ".env")

# Cargar configuración
config_file = project_root / "config" / "config.json"
with open(config_file) as f:
    config = json.load(f)

# Cargar variables desde .env
config['router_id'] = os.getenv('ROUTER_ID', config.get('router_id'))
config['interface_name'] = os.getenv('INTERFACE_NAME', config.get('interface_name'))
config['whatsapp_api_url'] = os.getenv('WHATSAPP_API_URL', config.get('whatsapp_api_url'))

# Parsear array de grupos de WhatsApp desde .env
whatsapp_groups_env = os.getenv('WHATSAPP_GROUP_IDS')
if whatsapp_groups_env:
    try:
        config['whatsapp_group_ids'] = json.loads(whatsapp_groups_env)
    except json.JSONDecodeError:
        pass

def test_whatsapp():
    """Prueba el envío de un mensaje de WhatsApp."""

    if not config.get('enable_whatsapp', False):
        print("❌ WhatsApp está deshabilitado en la configuración")
        return False

    group_ids = config.get('whatsapp_group_ids', [config.get('whatsapp_group_id')])

    print("="*60)
    print("🧪 Prueba de Notificación WhatsApp")
    print("="*60)
    print(f"API URL: {config['whatsapp_api_url']}")
    print(f"Grupos configurados: {len(group_ids)}")
    for idx, group_id in enumerate(group_ids, 1):
        print(f"  {idx}. {group_id}")
    print()

    # Mensaje de prueba
    message = f"""🧪 *Prueba de Notificación SFP Monitor*

Este es un mensaje de prueba del monitor de SFP.

Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Router: {config['router_id']}
Interfaz: {config['interface_name']}

Si recibes este mensaje, la integración con WhatsApp está funcionando correctamente! ✅"""

    success_count = 0
    total_groups = len(group_ids)

    print("📤 Enviando mensaje de prueba a todos los grupos...")
    print()

    for idx, group_id in enumerate(group_ids, 1):
        try:
            print(f"Grupo {idx}/{total_groups}: {group_id}")
            url = config['whatsapp_api_url']
            payload = {
                "target": group_id,
                "message": message
            }
            headers = {
                "Content-Type": "application/json"
            }

            response = requests.post(url, json=payload, headers=headers, timeout=10)

            if response.status_code == 200:
                print(f"  ✅ Enviado exitosamente!")
                print(f"  Respuesta: {response.text}")
                success_count += 1
            else:
                print(f"  ❌ Error: HTTP {response.status_code}")
                print(f"  Respuesta: {response.text}")

        except Exception as e:
            print(f"  ❌ Error: {e}")

        print()

    print("="*60)
    print(f"📊 Resultado: {success_count}/{total_groups} grupos notificados")
    print("="*60)

    return success_count > 0

if __name__ == "__main__":
    test_whatsapp()
