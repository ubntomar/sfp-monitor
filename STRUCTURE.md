# Estructura del Proyecto

## Organización de Directorios

```
sfp-monitor/
├── config/                 # Archivos de configuración
│   ├── config.json         # Configuración principal (gitignored)
│   └── config.example.json # Ejemplo de configuración
├── src/                    # Código fuente
│   └── monitor.py          # Monitor principal
├── scripts/                # Scripts de instalación y mantenimiento
│   ├── install-service.sh  # Instalar servicio systemd
│   └── update-service.sh   # Actualizar servicio existente
├── tests/                  # Scripts de prueba
│   ├── test_ntfy.py        # Prueba de notificaciones ntfy
│   ├── test_once.py        # Prueba única del monitor
│   ├── test_ping.py        # Prueba de ping al modem
│   └── test_whatsapp.py    # Prueba de WhatsApp
├── .env                    # Variables de entorno (gitignored)
├── .env.example            # Ejemplo de variables de entorno
├── .gitignore              # Archivos ignorados por git
├── requirements.txt        # Dependencias Python
├── monitor_state.json      # Estado del monitor (gitignored)
└── README.md               # Documentación principal
```

## Archivos de Configuración

### .env (Variables de Entorno)
Contiene valores sensibles y específicos de tu instalación:
- Credenciales del router MikroTik
- URLs y claves de APIs
- Rutas del sistema

**IMPORTANTE**: Este archivo NO se debe versionar en git.

### config/config.json
Configuración general del monitor:
- Intervalos de verificación
- Configuración de alertas
- Tópicos de ntfy
- Cooldown de alertas

## Instalación

1. Copiar el archivo de ejemplo de variables de entorno:
   ```bash
   cp .env.example .env
   ```

2. Editar `.env` con tus valores reales:
   ```bash
   nano .env
   ```

3. Copiar el archivo de configuración de ejemplo:
   ```bash
   cp config/config.example.json config/config.json
   ```

4. Instalar el servicio systemd:
   ```bash
   sudo ./scripts/install-service.sh
   ```

## Actualizar Servicio Existente

Si ya tienes el servicio instalado y quieres actualizar a la nueva estructura:

```bash
sudo ./scripts/update-service.sh
```

## Pruebas

Ejecutar pruebas desde la raíz del proyecto:

```bash
# Probar notificaciones ntfy
python3 tests/test_ntfy.py

# Probar una verificación única
python3 tests/test_once.py

# Probar ping al modem
python3 tests/test_ping.py

# Probar WhatsApp
python3 tests/test_whatsapp.py
```

## Comandos Útiles

```bash
# Ver estado del servicio
sudo systemctl status sfp-monitor

# Ver logs en tiempo real
sudo journalctl -u sfp-monitor -f

# Reiniciar servicio
sudo systemctl restart sfp-monitor

# Detener servicio
sudo systemctl stop sfp-monitor

# Iniciar servicio
sudo systemctl start sfp-monitor
```

## Migración desde Versión Anterior

Los archivos antiguos de la raíz fueron movidos a la carpeta `old/`:
- `monitor.py` → `src/monitor.py`
- `test_*.py` → `tests/`
- `install-service.sh` → `scripts/`
- `config.json` → `config/config.json`

Puedes eliminar la carpeta `old/` cuando estés seguro de que todo funciona correctamente:

```bash
rm -rf old/
```

## Notas de Seguridad

- El archivo `.env` contiene datos sensibles y NO debe compartirse
- El archivo `config/config.json` también puede contener datos sensibles
- Ambos archivos están en `.gitignore` para prevenir commits accidentales
- Usa los archivos `.example` como plantillas para nuevas instalaciones
