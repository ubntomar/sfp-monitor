# 🔍 Monitor de SFP para MikroTik

Monitor automático que verifica constantemente el estado del cable de fibra óptica en interfaces SFP de routers MikroTik y envía alertas vía **ntfy** y **WhatsApp** cuando detecta desconexiones.

## 🎯 Características

- ✅ Monitoreo continuo del estado del cable SFP/fibra
- 🚨 Alertas instantáneas vía ntfy cuando se desconecta el cable
- 💬 Notificaciones a múltiples grupos de WhatsApp
- 📊 Detección de cambios de estado (conectado ↔ desconectado)
- ⚠️ Detección de router apagado/inalcanzable
- ⏱️ Tiempo transcurrido en lenguaje humano al reconectar
- ⏰ Sistema de cooldown para evitar spam de alertas
- 💾 Persistencia del estado entre reinicios
- 🔄 Servicio systemd con reinicio automático
- 📁 Rotación automática de logs (máximo 100MB)

## 📋 Requisitos

- Python 3.7+
- Acceso al sistema MikroTik Manager (MCP)
- Conexión a Internet para enviar alertas ntfy

## 🚀 Instalación

### 1. Instalar dependencias

```bash
cd ~/sfp-monitor
pip3 install -r requirements.txt
```

### 2. Configurar

Edita `config.json` con tus parámetros:

```json
{
  "router_id": "router-146",
  "interface_name": "wan2-sfp+-tienda",
  "check_interval_seconds": 60,
  "ntfy_topic": "sfp-monitor",
  "ntfy_server": "https://ntfy.sh",
  "mikrotik_manager_path": "/home/orangepi/mikrotik-manager",
  "alert_cooldown_minutes": 15,
  "whatsapp_api_url": "http://10.0.0.14:8050/api/send-message",
  "whatsapp_group_ids": [
    "573147654655-1554480079",
    "573213011018-1440435780"
  ],
  "enable_whatsapp": true
}
```

**Parámetros:**

- `router_id`: ID del router en la configuración de MikroTik Manager
- `interface_name`: Nombre de la interfaz SFP a monitorear
- `check_interval_seconds`: Intervalo entre verificaciones (en segundos)
- `ntfy_topic`: Topic de ntfy para las alertas
- `ntfy_server`: Servidor ntfy (default: https://ntfy.sh)
- `mikrotik_manager_path`: Path al proyecto MikroTik Manager
- `alert_cooldown_minutes`: Tiempo mínimo entre alertas (para evitar spam)
- `whatsapp_api_url`: URL de la API de WhatsApp para enviar mensajes
- `whatsapp_group_ids`: Lista de IDs de grupos de WhatsApp a notificar
- `enable_whatsapp`: Habilitar/deshabilitar notificaciones de WhatsApp

## 🎮 Uso

### Modo Manual (Testing)

```bash
cd ~/sfp-monitor
python3 monitor.py
```

Salida esperada:
```
============================================================
🚀 Monitor de SFP Iniciado
============================================================
Router: router-146
Interfaz: wan2-sfp+-tienda
Intervalo: 60s
Ntfy Topic: sfp-monitor
WhatsApp: ✅ Habilitado
Grupos WhatsApp: 2 grupo(s)
  1. 573147654655-1554480079
  2. 573213011018-1440435780
Cooldown: 15 minutos
============================================================

============================================================
🔍 Verificando wan2-sfp+-tienda en router-146
⏰ 2025-12-15 03:45:00
📊 Estado: connected
⚡ Velocidad: 10Gbps
🔄 Full Duplex: True
✓ Sin cambios desde última verificación
```

### Instalar como Servicio Systemd

```bash
cd ~/sfp-monitor
sudo ./install-service.sh
```

Esto creará un servicio que:
- Se inicia automáticamente al arrancar el sistema
- Se reinicia automáticamente si falla
- Registra logs en journald

### Comandos del Servicio

```bash
# Ver estado
sudo systemctl status sfp-monitor

# Ver logs en tiempo real
sudo journalctl -u sfp-monitor -f

# Reiniciar
sudo systemctl restart sfp-monitor

# Detener
sudo systemctl stop sfp-monitor

# Deshabilitar auto-inicio
sudo systemctl disable sfp-monitor
```

## 📱 Recibir Alertas

### Opción 1: Usar ntfy.sh (Público)

1. Instala la app ntfy en tu teléfono: https://ntfy.sh/app
2. Suscríbete al topic configurado (ej: `mikrotik-alerts`)
3. Recibirás notificaciones push cuando el cable se desconecte

### Opción 2: Servidor ntfy Propio

Si prefieres mayor privacidad, puedes instalar tu propio servidor ntfy:

```bash
# Instalar ntfy server
sudo apt install ntfy

# O con Docker
docker run -d -p 80:80 binwiederhier/ntfy serve
```

Luego actualiza `ntfy_server` en `config.json`:
```json
{
  "ntfy_server": "http://tu-servidor:80"
}
```

### Opción 3: WhatsApp

El monitor puede enviar notificaciones a uno o múltiples grupos de WhatsApp usando una API de WhatsApp Business.

#### Configuración:

1. **Obtener el ID del grupo**: Contacta con tu proveedor de API de WhatsApp para obtener los IDs de los grupos.

2. **Actualizar config.json**:
```json
{
  "whatsapp_api_url": "http://tu-servidor:8050/api/send-message",
  "whatsapp_group_ids": [
    "573147654655-1554480079",
    "573213011018-1440435780"
  ],
  "enable_whatsapp": true
}
```

3. **Probar la configuración**:
```bash
cd ~/sfp-monitor
python3 test_whatsapp.py
```

Esto enviará un mensaje de prueba a todos los grupos configurados.

#### Deshabilitar WhatsApp temporalmente:

```json
{
  "enable_whatsapp": false
}
```

## 🔍 Cómo Funciona

1. **Verificación periódica**: Cada 60 segundos (configurable), el monitor ejecuta el comando MikroTik:
   ```
   /interface ethernet monitor [interface] once
   ```

2. **Detección de estado**: Parsea la salida para detectar:
   - `link-ok` / `connected` → Cable conectado
   - `no-link` / `disconnected` → Cable desconectado
   - `unknown` → Estado indeterminado (se registra en logs pero NO se notifica)
   - Error de conexión → Router apagado/inalcanzable

3. **Comparación**: Compara el estado actual con el estado anterior

4. **Alertas**: Si detecta un cambio de estado:
   - **Desconexión** (`no-link`, `disconnected`) → Envía alerta con prioridad ALTA (🚨) a ntfy y WhatsApp
   - **Estado unknown** → Solo se registra en logs, NO se envían notificaciones (evita falsos positivos)
   - **Reconexión** → Envía alerta con prioridad MEDIA (✅) a ntfy y WhatsApp + tiempo transcurrido
   - **Router inalcanzable** → Envía alerta de advertencia (⚠️)
   - **Router disponible** → Envía alerta de reconexión (✅)

5. **Tiempo transcurrido**: Al reconectar, calcula y muestra el tiempo en lenguaje humano:
   - "2 horas y 15 minutos"
   - "1 día, 3 horas y 45 minutos"
   - "menos de 1 segundo"

6. **Cooldown**: Espera 15 minutos antes de enviar otra alerta del mismo tipo (evita spam)

7. **Múltiples canales**: Las alertas se envían simultáneamente a:
   - ntfy (notificaciones push)
   - WhatsApp (todos los grupos configurados)

## 📊 Ejemplos de Alertas

### Alerta de Desconexión (ntfy)

```
🚨 Cable SFP Desconectado

⚠️ El cable de fibra en wan2-sfp+-tienda
del router router-146 se ha DESCONECTADO.

Estado: no-link
Hora: 2025-12-15 15:30:45
```

### Alerta de Desconexión (WhatsApp)

```
🚨 *Cable SFP Desconectado*

⚠️ El cable de fibra en wan2-sfp+-tienda
del router router-146 se ha DESCONECTADO.

Estado: no-link
Hora: 2025-12-15 15:30:45
```

### Alerta de Reconexión (ntfy)

```
✅ Cable SFP Reconectado

✅ El cable de fibra en wan2-sfp+-tienda
del router router-146 se ha RECONECTADO.

Estado: connected
Velocidad: 10Gbps
Tiempo desconectado: 2 horas y 15 minutos
Hora: 2025-12-15 15:35:12
```

### Alerta de Reconexión (WhatsApp)

```
✅ *Cable SFP Reconectado*

✅ El cable de fibra en wan2-sfp+-tienda
del router router-146 se ha RECONECTADO.

Estado: connected
Velocidad: 10Gbps
Tiempo desconectado: 2 horas y 15 minutos
Hora: 2025-12-15 15:35:12
```

### Alerta de Router Inalcanzable

```
⚠️ Router Inalcanzable

⚠️ No se puede conectar al router router-146.

El router puede estar apagado o sin conexión de red.
Hora: 2025-12-15 16:00:00
```

## 🛠️ Troubleshooting

### Recibo muchas notificaciones de "Cable Desconectado" pero el cable está conectado

Esto se debe a estados `unknown` transitorios. A partir de la v2.1, el monitor **ignora el estado `unknown`** para notificaciones:
- Los estados `unknown` se registran en los logs para debugging
- NO se envían notificaciones cuando el estado es `unknown`
- Solo se notifica cuando el estado es explícitamente `no-link` o `disconnected`

Puedes verificar en los logs si hay muchos estados `unknown`:
```bash
sudo journalctl -u sfp-monitor -n 100 | grep "unknown"
```

### Error: "No se encontró config.json"

```bash
cd ~/sfp-monitor
# Verifica que existe el archivo
ls -la config.json
```

### Error: "No module named 'mikrotik_tools'"

Verifica que el path en `config.json` sea correcto:
```json
{
  "mikrotik_manager_path": "/home/orangepi/mikrotik-manager"
}
```

### No recibo alertas de ntfy

1. Verifica que el topic es correcto
2. Prueba manualmente:
   ```bash
   curl -d "Test" https://ntfy.sh/sfp-monitor
   ```
3. Verifica que la app esté suscrita al topic correcto

### No recibo alertas de WhatsApp

1. Verifica que `enable_whatsapp` esté en `true`
2. Ejecuta el script de prueba:
   ```bash
   cd ~/sfp-monitor
   python3 test_whatsapp.py
   ```
3. Verifica que la API de WhatsApp esté funcionando:
   ```bash
   curl -X POST http://10.0.0.14:8050/api/send-message \
     -H "Content-Type: application/json" \
     -d '{"target": "TU-GRUPO-ID", "message": "Test"}'
   ```
4. Revisa los logs del monitor para ver si hay errores de conexión

### El servicio no inicia

```bash
# Ver logs de error
sudo journalctl -u sfp-monitor -n 50

# Verificar permisos
ls -la ~/sfp-monitor/monitor.py

# Hacer ejecutable
chmod +x ~/sfp-monitor/monitor.py
```

## 📝 Archivos Generados

- `monitor_state.json`: Estado actual del monitor (último estado, última alerta, tiempo de desconexión)
- Logs en systemd: Accesibles vía `journalctl -u sfp-monitor`

## 📁 Gestión de Logs

El servicio está configurado con **rotación automática** de logs para evitar llenar el disco:

### Límites Configurados:
- **Máximo 100MB** de logs persistentes
- **Máximo 50MB** en runtime
- **Retención: 1 mes** máximo
- **Rotación: Semanal** automática

### Comandos Útiles de Logs:

```bash
# Ver logs en tiempo real
sudo journalctl -u sfp-monitor -f

# Ver últimas 100 líneas
sudo journalctl -u sfp-monitor -n 100

# Ver logs desde hoy
sudo journalctl -u sfp-monitor --since today

# Ver logs de las últimas 2 horas
sudo journalctl -u sfp-monitor --since "2 hours ago"

# Ver uso actual de disco de todos los logs
sudo journalctl --disk-usage

# Limpiar logs mayores a 7 días
sudo journalctl --vacuum-time=7d

# Limpiar logs si superan 50MB
sudo journalctl --vacuum-size=50M
```

### Archivo de Configuración:
- `/etc/systemd/journald.conf.d/sfp-monitor.conf`

## 🔄 Actualizar Configuración

Para cambiar la configuración sin detener el servicio:

```bash
# Editar config
nano ~/sfp-monitor/config.json

# Reiniciar servicio
sudo systemctl restart sfp-monitor
```

## 📚 Integración con MikroTik Manager

Este monitor usa las herramientas del proyecto MikroTik Manager:
- Reutiliza el cliente SSH existente
- Usa los parsers de salida de RouterOS
- Comparte la configuración de routers

## ❓ Preguntas Frecuentes

### ¿Cada cuánto verifica el estado del cable?
Cada **60 segundos** (configurable en `check_interval_seconds` del config.json).

### ¿Me va a inundar de notificaciones?
No. El sistema tiene **cooldown de 15 minutos** entre alertas del mismo tipo. Solo notifica cuando detecta **cambios de estado**.

### ¿Qué pasa si el router está apagado?
El monitor detecta cuando el router está inalcanzable y envía una notificación específica de "Router Inalcanzable".

### ¿Los logs van a llenar mi disco?
No. El sistema está configurado con **rotación automática**:
- Máximo 100MB de logs
- Retención máxima de 1 mes
- Limpieza automática semanal

### ¿Cómo sé cuánto tiempo estuvo desconectado?
Cuando se reconecta el cable, la notificación incluye el **tiempo transcurrido en lenguaje humano** (ej: "2 horas y 15 minutos").

### ¿Puedo cambiar el intervalo de verificación?
Sí. Edita `check_interval_seconds` en `config.json` y reinicia el servicio con `sudo systemctl restart sfp-monitor`.

### ¿Funciona si reinicio el servidor?
Sí. El servicio está configurado para **iniciarse automáticamente** al arrancar el sistema.

## 💡 Ideas de Extensión

- [ ] Monitorear múltiples interfaces simultáneamente
- [ ] Graficar histórico de desconexiones
- [ ] Integrar con Grafana/Prometheus
- [ ] Alertas por email además de ntfy y WhatsApp
- [ ] Dashboard web con estado en tiempo real
- [x] Notificaciones a múltiples grupos de WhatsApp
- [x] Detección de router apagado/inalcanzable
- [x] Tiempo transcurrido en lenguaje humano
- [x] Rotación automática de logs

---

**Versión:** 2.1
**Fecha:** 2025-12-15
**Autor:** Claude Code

## 📜 Changelog

### v2.1 (2025-12-15)
- 🐛 **Fix crítico**: Estado `unknown` ahora se ignora para notificaciones (evita falsos positivos)
- 📝 Los estados `unknown` se siguen registrando en logs para debugging
- ✅ Solo se notifican desconexiones con estados explícitos (`no-link`, `disconnected`)

### v2.0 (2025-12-15)
- ✨ Detección de router apagado/inalcanzable
- ✨ Tiempo transcurrido en lenguaje humano al reconectar
- ✨ Notificaciones a múltiples grupos de WhatsApp
- ✨ Rotación automática de logs (máximo 100MB)
- ✨ Configuración de buffering de Python en servicio
- 🐛 Corrección de logs en journald

### v1.0 (2025-12-12)
- 🎉 Versión inicial
- ✅ Monitoreo básico de SFP
- ✅ Notificaciones vía ntfy
- ✅ Sistema de cooldown
