#!/usr/bin/env python3
"""
Monitor de SFP para MikroTik
Monitorea constantemente el estado del cable de fibra en interfaces SFP
y envía alertas vía ntfy cuando se detecta desconexión.
"""

import sys
import os
import json
import time
import requests
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Intentar cargar dotenv si está disponible
try:
    from dotenv import load_dotenv
    load_dotenv()
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False
    print("⚠️  python-dotenv no disponible, usando solo config.json")

# Cargar config.json primero para obtener mikrotik_manager_path
config_file_path = Path(__file__).parent.parent / "config" / "config.json"
if not config_file_path.exists():
    config_file_path = Path(__file__).parent.parent / "config.json"

with open(config_file_path) as f:
    temp_config = json.load(f)

# Agregar el path del MCP al PYTHONPATH
mikrotik_manager_path = os.getenv('MIKROTIK_MANAGER_PATH') if DOTENV_AVAILABLE else None
if not mikrotik_manager_path:
    mikrotik_manager_path = temp_config.get('mikrotik_manager_path')
    if not mikrotik_manager_path:
        raise ValueError("mikrotik_manager_path no está configurado en config.json ni en .env")

sys.path.insert(0, os.path.join(mikrotik_manager_path, 'mcp-servers/mikrotik/src'))

from mikrotik_tools import MikrotikTools


class SFPMonitor:
    """Monitor de estado de interfaces SFP."""

    def __init__(self, config_path: str = "config.json"):
        """Inicializa el monitor."""
        self.config_path = config_path
        self.load_config()
        self.tools = MikrotikTools()
        self.last_alert_time = None
        self.last_status = None
        self.disconnection_time = None
        # State file en la raíz del proyecto
        self.state_file = Path(__file__).parent.parent / "monitor_state.json"
        self.load_state()

    def load_config(self):
        """Carga la configuración desde el archivo JSON y variables de entorno."""
        # Cargar configuración básica desde JSON
        config_file = Path(__file__).parent / "config" / "config.json"
        if not config_file.exists():
            # Fallback a la ubicación antigua por compatibilidad
            config_file = Path(self.config_path)

        with open(config_file) as f:
            self.config = json.load(f)

        # Sobrescribir con variables de entorno (tienen prioridad)
        self.config['router_id'] = os.getenv('ROUTER_ID', self.config.get('router_id'))
        self.config['interface_name'] = os.getenv('INTERFACE_NAME', self.config.get('interface_name'))
        self.config['mikrotik_manager_path'] = os.getenv('MIKROTIK_MANAGER_PATH', self.config.get('mikrotik_manager_path'))
        self.config['whatsapp_api_url'] = os.getenv('WHATSAPP_API_URL', self.config.get('whatsapp_api_url'))

        # Parsear array de grupos de WhatsApp desde .env
        whatsapp_groups_env = os.getenv('WHATSAPP_GROUP_IDS')
        if whatsapp_groups_env:
            try:
                self.config['whatsapp_group_ids'] = json.loads(whatsapp_groups_env)
            except json.JSONDecodeError:
                print("⚠️  Error al parsear WHATSAPP_GROUP_IDS del .env, usando config.json")

        # Configuración del modem
        modem_ip = os.getenv('MODEM_MOVISTAR_IP')
        if modem_ip:
            self.config['modem_movistar_ip'] = modem_ip

        modem_name = os.getenv('MODEM_MOVISTAR_NAME')
        if modem_name:
            self.config['modem_movistar_name'] = modem_name

    def load_state(self):
        """Carga el estado anterior del monitor."""
        if self.state_file.exists():
            with open(self.state_file) as f:
                state = json.load(f)
                if state.get('last_alert_time'):
                    self.last_alert_time = datetime.fromisoformat(state['last_alert_time'])
                if state.get('disconnection_time'):
                    self.disconnection_time = datetime.fromisoformat(state['disconnection_time'])
                self.last_status = state.get('last_status')

    def save_state(self):
        """Guarda el estado actual del monitor."""
        state = {
            'last_alert_time': self.last_alert_time.isoformat() if self.last_alert_time else None,
            'disconnection_time': self.disconnection_time.isoformat() if self.disconnection_time else None,
            'last_status': self.last_status,
            'last_update': datetime.now().isoformat()
        }
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)

    def check_cable_status(self):
        """
        Verifica el estado del cable SFP.

        Returns:
            dict: Información del estado del cable
        """
        try:
            result = self.tools.check_cable_status(
                self.config['router_id'],
                self.config['interface_name']
            )
            return {
                'success': True,
                'status': result.get('status', 'unknown'),
                'rate': result.get('rate', 'unknown'),
                'full_duplex': result.get('full_duplex', False),
                'interface': result.get('requested_name', self.config['interface_name']),
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def format_time_elapsed(self, start_time: datetime) -> str:
        """
        Formatea el tiempo transcurrido en lenguaje humano.

        Args:
            start_time: Tiempo inicial

        Returns:
            str: Tiempo transcurrido en formato legible
        """
        if start_time is None:
            return "desconocido"

        elapsed = datetime.now() - start_time
        total_seconds = int(elapsed.total_seconds())

        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        parts = []
        if days > 0:
            parts.append(f"{days} día{'s' if days != 1 else ''}")
        if hours > 0:
            parts.append(f"{hours} hora{'s' if hours != 1 else ''}")
        if minutes > 0:
            parts.append(f"{minutes} minuto{'s' if minutes != 1 else ''}")
        if not parts and seconds > 0:
            parts.append(f"{seconds} segundo{'s' if seconds != 1 else ''}")

        if len(parts) == 0:
            return "menos de 1 segundo"
        elif len(parts) == 1:
            return parts[0]
        else:
            return ", ".join(parts[:-1]) + f" y {parts[-1]}"

    def check_ping(self, ip_address: str, timeout: int = 2) -> bool:
        """
        Verifica si una dirección IP responde a ping.

        Args:
            ip_address: Dirección IP a verificar
            timeout: Timeout en segundos (default: 2)

        Returns:
            bool: True si responde, False si no responde
        """
        try:
            # Ejecutar ping con:
            # -c 1: solo un paquete
            # -W timeout: timeout en segundos
            # -q: modo silencioso (quiet)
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

    def should_send_alert(self):
        """
        Determina si se debe enviar una alerta basándose en el cooldown.

        Returns:
            bool: True si se puede enviar alerta, False si está en cooldown
        """
        if self.last_alert_time is None:
            return True

        cooldown = timedelta(minutes=self.config['alert_cooldown_minutes'])
        time_since_last_alert = datetime.now() - self.last_alert_time

        return time_since_last_alert > cooldown

    def send_ntfy_alert(self, title: str, message: str, priority: int = 4, tags: list = None):
        """
        Envía una alerta vía ntfy.

        Args:
            title: Título de la notificación
            message: Mensaje de la notificación
            priority: Prioridad (1-5, siendo 5 urgente)
            tags: Lista de tags/emojis para la notificación
        """
        if not self.should_send_alert():
            cooldown_remaining = self.config['alert_cooldown_minutes'] - \
                                (datetime.now() - self.last_alert_time).total_seconds() / 60
            print(f"⏸️  Alerta en cooldown. {cooldown_remaining:.1f} minutos restantes")
            return False

        try:
            url = f"{self.config['ntfy_server']}/{self.config['ntfy_topic']}"
            headers = {
                "Title": title,
                "Priority": str(priority),
            }

            if tags:
                headers["Tags"] = ",".join(tags)

            response = requests.post(url, data=message.encode('utf-8'), headers=headers)

            if response.status_code == 200:
                print(f"✅ Alerta enviada: {title}")
                self.last_alert_time = datetime.now()
                self.save_state()
                return True
            else:
                print(f"❌ Error al enviar alerta: HTTP {response.status_code}")
                return False

        except Exception as e:
            print(f"❌ Error al enviar alerta: {e}")
            return False

    def send_whatsapp_alert(self, message: str):
        """
        Envía una alerta vía WhatsApp usando la API configurada.
        Soporta envío a múltiples grupos.

        Args:
            message: Mensaje a enviar a los grupos de WhatsApp

        Returns:
            bool: True si se envió correctamente a al menos un grupo, False en caso contrario
        """
        if not self.config.get('enable_whatsapp', False):
            return False

        group_ids = self.config.get('whatsapp_group_ids', [])
        if not group_ids:
            # Fallback a la configuración antigua (un solo grupo)
            group_ids = [self.config.get('whatsapp_group_id')]

        success_count = 0
        total_groups = len(group_ids)

        for group_id in group_ids:
            try:
                url = self.config['whatsapp_api_url']
                payload = {
                    "target": group_id,
                    "message": message
                }
                headers = {
                    "Content-Type": "application/json"
                }

                response = requests.post(url, json=payload, headers=headers, timeout=10)

                if response.status_code == 200:
                    print(f"✅ Mensaje WhatsApp enviado al grupo {group_id}")
                    success_count += 1
                else:
                    print(f"❌ Error al enviar mensaje WhatsApp a {group_id}: HTTP {response.status_code}")
                    print(f"   Respuesta: {response.text}")

            except Exception as e:
                print(f"❌ Error al enviar mensaje WhatsApp a {group_id}: {e}")

        if success_count > 0:
            print(f"📊 WhatsApp: {success_count}/{total_groups} grupos notificados")
            return True

        return False

    def run_check(self):
        """Ejecuta una verificación del estado del cable."""
        print(f"\n{'='*60}")
        print(f"🔍 Verificando {self.config['interface_name']} en {self.config['router_id']}")
        print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        status_info = self.check_cable_status()

        if not status_info['success']:
            error_msg = status_info.get('error', 'Error desconocido')
            print(f"❌ Error al verificar estado: {error_msg}")

            # Detectar si es un error de conexión (router apagado/inalcanzable)
            if 'Connection' in error_msg or 'timeout' in error_msg.lower() or 'Unreachable' in error_msg:
                current_status = 'router-unreachable'

                # Si el estado cambió, enviar alerta
                if self.last_status != current_status:
                    print(f"⚠️  Router inalcanzable detectado")
                    self.send_ntfy_alert(
                        title="⚠️ Router Inalcanzable",
                        message=f"⚠️ No se puede conectar al router {self.config['router_id']}.\n\n"
                               f"El router puede estar apagado o sin conexión de red.\n"
                               f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                        priority=5,
                        tags=["warning", "sos"]
                    )
                    self.send_whatsapp_alert(
                        message=f"⚠️ *Router Inalcanzable*\n\n"
                               f"No se puede conectar al router {self.config['router_id']}.\n\n"
                               f"El router puede estar apagado o sin conexión de red.\n"
                               f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    )
                    self.last_status = current_status
                    self.save_state()
            return

        current_status = status_info['status']
        print(f"📊 Estado: {current_status}")
        print(f"⚡ Velocidad: {status_info.get('rate', 'N/A')}")
        print(f"🔄 Full Duplex: {status_info.get('full_duplex', False)}")

        # Detectar cambio de estado
        if self.last_status != current_status:
            print(f"⚠️  Cambio de estado detectado: {self.last_status} → {current_status}")

            # Ignorar estado 'unknown' para notificaciones (solo se registra en logs)
            if current_status == 'unknown':
                print(f"ℹ️  Estado 'unknown' detectado - se registra en logs pero NO se envían notificaciones")
                self.last_status = current_status
                self.save_state()
                return

            # Enviar alerta si el cable se desconectó (solo para estados explícitos)
            if current_status in ['disconnected', 'no-link']:
                # Guardar el momento de la desconexión
                self.disconnection_time = datetime.now()

                # Verificar si el modem Movistar responde a ping
                modem_status = "N/A"
                if self.config.get('modem_movistar_ip'):
                    modem_ip = self.config['modem_movistar_ip']
                    modem_name = self.config.get('modem_movistar_name', 'Modem Movistar')
                    print(f"🔍 Verificando ping a {modem_name} ({modem_ip})...")
                    responds = self.check_ping(modem_ip)
                    modem_status = "✅ SÍ responde" if responds else "❌ NO responde"
                    print(f"   {modem_status}")

                alert_message = (f"⚠️ El cable de fibra en {self.config['interface_name']} "
                               f"del router {self.config['router_id']} se ha DESCONECTADO.\n\n"
                               f"Estado: {current_status}\n"
                               f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                # Agregar información del modem si está configurado
                if self.config.get('modem_movistar_ip'):
                    modem_name = self.config.get('modem_movistar_name', 'Modem Movistar')
                    alert_message += f"\n\n📡 {modem_name}:\n{modem_status}"

                self.send_ntfy_alert(
                    title="🚨 Cable SFP Desconectado",
                    message=alert_message,
                    priority=5,
                    tags=["warning", "rotating_light"]
                )

                # Enviar también por WhatsApp
                self.send_whatsapp_alert(
                    message=f"🚨 *Cable SFP Desconectado*\n\n{alert_message}"
                )
            # Enviar alerta si el cable se reconectó (solo si venía de un estado de desconexión real)
            elif (self.last_status in ['disconnected', 'no-link', 'router-unreachable'] and
                  current_status == 'connected'):

                # Calcular tiempo transcurrido
                time_elapsed = self.format_time_elapsed(self.disconnection_time)

                alert_message = (f"✅ El cable de fibra en {self.config['interface_name']} "
                               f"del router {self.config['router_id']} se ha RECONECTADO.\n\n"
                               f"Estado: {current_status}\n"
                               f"Velocidad: {status_info.get('rate', 'N/A')}\n"
                               f"Tiempo desconectado: {time_elapsed}\n"
                               f"Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                self.send_ntfy_alert(
                    title="✅ Cable SFP Reconectado",
                    message=alert_message,
                    priority=3,
                    tags=["white_check_mark", "signal_strength"]
                )

                # Enviar también por WhatsApp
                self.send_whatsapp_alert(
                    message=f"✅ *Cable SFP Reconectado*\n\n{alert_message}"
                )

                # Limpiar el tiempo de desconexión
                self.disconnection_time = None

            self.last_status = current_status
            self.save_state()
        else:
            print(f"✓ Sin cambios desde última verificación")

    def run_continuous(self):
        """Ejecuta el monitor continuamente."""
        print("="*60)
        print("🚀 Monitor de SFP Iniciado")
        print("="*60)
        print(f"Router: {self.config['router_id']}")
        print(f"Interfaz: {self.config['interface_name']}")
        print(f"Intervalo: {self.config['check_interval_seconds']}s")
        print(f"Ntfy Topic: {self.config['ntfy_topic']}")
        print(f"WhatsApp: {'✅ Habilitado' if self.config.get('enable_whatsapp', False) else '❌ Deshabilitado'}")
        if self.config.get('enable_whatsapp', False):
            group_ids = self.config.get('whatsapp_group_ids', [self.config.get('whatsapp_group_id')])
            print(f"Grupos WhatsApp: {len(group_ids)} grupo(s)")
            for idx, group_id in enumerate(group_ids, 1):
                print(f"  {idx}. {group_id}")
        print(f"Cooldown: {self.config['alert_cooldown_minutes']} minutos")
        print("="*60)

        # Verificación inicial
        self.run_check()

        # Loop continuo
        try:
            while True:
                time.sleep(self.config['check_interval_seconds'])
                self.run_check()
        except KeyboardInterrupt:
            print("\n\n🛑 Monitor detenido por el usuario")
            sys.exit(0)


def main():
    """Función principal."""
    # Determinar path del archivo de configuración
    project_root = Path(__file__).parent.parent
    config_path = project_root / "config" / "config.json"

    # Fallback a la ubicación antigua por compatibilidad
    if not config_path.exists():
        config_path = project_root / "config.json"

    if not config_path.exists():
        print(f"❌ Error: No se encontró {config_path}")
        print("Por favor crea el archivo config.json en config/config.json o en la raíz")
        sys.exit(1)

    monitor = SFPMonitor(str(config_path))
    monitor.run_continuous()


if __name__ == "__main__":
    main()
