#!/usr/bin/env python3
"""
Test de alertas ntfy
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

# Cargar config
config_file = project_root / "config" / "config.json"
with open(config_file) as f:
    config = json.load(f)

# Cargar variables desde .env
config['router_id'] = os.getenv('ROUTER_ID', config.get('router_id'))
config['interface_name'] = os.getenv('INTERFACE_NAME', config.get('interface_name'))

print("="*60)
print("📱 Test de Alertas Ntfy")
print("="*60)
print(f"Servidor: {config['ntfy_server']}")
print(f"Topic: {config['ntfy_topic']}")
print("")

try:
    url = f"{config['ntfy_server']}/{config['ntfy_topic']}"

    # Enviar alerta de prueba
    headers = {
        "Title": "Test de Monitor SFP",
        "Priority": "3",
        "Tags": "white_check_mark,test_tube"
    }

    message = (
        f"✅ Test exitoso del monitor de SFP\n\n"
        f"Router: {config['router_id']}\n"
        f"Interfaz: {config['interface_name']}\n"
        f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"El sistema de alertas está funcionando correctamente."
    )

    print("📤 Enviando alerta de prueba...")
    response = requests.post(url, data=message.encode('utf-8'), headers=headers, timeout=10)

    if response.status_code == 200:
        print("✅ Alerta enviada exitosamente!")
        print("")
        print("📱 Verifica tu dispositivo:")
        print(f"   - Abre ntfy app o visita: {config['ntfy_server']}")
        print(f"   - Suscríbete al topic: {config['ntfy_topic']}")
        print("   - Deberías ver la notificación de prueba")
    else:
        print(f"❌ Error al enviar alerta: HTTP {response.status_code}")
        print(f"Respuesta: {response.text}")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("="*60)
