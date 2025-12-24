#!/usr/bin/env python3
"""
Script de prueba para verificar la función de ping
"""

import os
import json
import subprocess
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
project_root = Path(__file__).parent.parent
load_dotenv(project_root / ".env")

def check_ping(ip_address: str, timeout: int = 2) -> bool:
    """
    Verifica si una dirección IP responde a ping.

    Args:
        ip_address: Dirección IP a verificar
        timeout: Timeout en segundos (default: 2)

    Returns:
        bool: True si responde, False si no responde
    """
    try:
        result = subprocess.run(
            ['ping', '-c', '1', '-W', str(timeout), ip_address],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout + 1
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, Exception) as e:
        print(f"⚠️  Error al hacer ping a {ip_address}: {e}")
        return False

# Cargar configuración
config_file = project_root / "config" / "config.json"
with open(config_file) as f:
    config = json.load(f)

# Cargar variables desde .env
modem_ip = os.getenv('MODEM_MOVISTAR_IP', config.get('modem_movistar_ip'))
if modem_ip:
    config['modem_movistar_ip'] = modem_ip

modem_name = os.getenv('MODEM_MOVISTAR_NAME', config.get('modem_movistar_name'))
if modem_name:
    config['modem_movistar_name'] = modem_name

print("="*60)
print("🧪 Prueba de Función de Ping")
print("="*60)

if config.get('modem_movistar_ip'):
    modem_ip = config['modem_movistar_ip']
    modem_name = config.get('modem_movistar_name', 'Modem Movistar')

    print(f"\n📡 {modem_name}")
    print(f"IP: {modem_ip}")
    print(f"\n🔍 Haciendo ping...")

    responds = check_ping(modem_ip)

    if responds:
        print(f"✅ SÍ responde - La IP está accesible")
    else:
        print(f"❌ NO responde - La IP no está accesible")
else:
    print("\n⚠️  No hay configuración de modem_movistar_ip en config.json")

print("\n" + "="*60)
