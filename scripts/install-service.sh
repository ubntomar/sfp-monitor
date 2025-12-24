#!/bin/bash
# Script para instalar el monitor de SFP como servicio systemd

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SERVICE_NAME="sfp-monitor"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
USER=$(whoami)

echo "============================================"
echo "Instalador de Servicio: Monitor de SFP"
echo "============================================"
echo ""

# Verificar que se ejecuta con sudo
if [ "$EUID" -ne 0 ]; then
    echo "❌ Error: Este script debe ejecutarse con sudo"
    echo "Ejecuta: sudo ./install-service.sh"
    exit 1
fi

# Verificar que existe monitor.py
if [ ! -f "$PROJECT_ROOT/src/monitor.py" ]; then
    echo "❌ Error: No se encontró monitor.py en $PROJECT_ROOT/src/"
    exit 1
fi

# Verificar que existe el archivo .env
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    echo "⚠️  Advertencia: No se encontró archivo .env en $PROJECT_ROOT"
    echo "   Copia .env.example a .env y configúralo antes de continuar"
    exit 1
fi

# Hacer ejecutable el script
chmod +x "$PROJECT_ROOT/src/monitor.py"

echo "📝 Creando archivo de servicio systemd..."

# Crear archivo de servicio
cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=Monitor de SFP para MikroTik
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_ROOT
ExecStart=/usr/bin/python3 -u $PROJECT_ROOT/src/monitor.py
Restart=always
RestartSec=10

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=$SERVICE_NAME

# Limitar uso de memoria del log
LogLevelMax=info
LogRateLimitIntervalSec=30s
LogRateLimitBurst=100

[Install]
WantedBy=multi-user.target
EOF

echo "✅ Archivo de servicio creado: $SERVICE_FILE"
echo ""

# Configurar rotación de logs en journald
echo "📝 Configurando rotación de logs..."
JOURNALD_CONF="/etc/systemd/journald.conf.d"
mkdir -p "$JOURNALD_CONF"

cat > "$JOURNALD_CONF/sfp-monitor.conf" <<EOF
# Configuración de logs para sfp-monitor
# Limita el uso de disco para evitar que los logs llenen el almacenamiento

[Journal]
# Limitar tamaño máximo de logs persistentes a 100MB
SystemMaxUse=100M

# Limitar tamaño máximo de logs en runtime a 50MB
RuntimeMaxUse=50M

# Mantener máximo 50MB por archivo de log
SystemMaxFileSize=50M

# Mantener logs de máximo 1 mes
MaxRetentionSec=2592000

# Limpiar logs más antiguos si se supera el espacio
MaxFileSec=1week
EOF

echo "✅ Configuración de rotación de logs creada"
echo ""

# Recargar journald
echo "🔄 Recargando journald..."
systemctl restart systemd-journald

# Recargar systemd
echo "🔄 Recargando systemd..."
systemctl daemon-reload

# Habilitar el servicio
echo "✅ Habilitando servicio para inicio automático..."
systemctl enable $SERVICE_NAME

# Iniciar el servicio
echo "🚀 Iniciando servicio..."
systemctl start $SERVICE_NAME

# Esperar un momento
sleep 2

# Mostrar estado
echo ""
echo "============================================"
echo "📊 Estado del Servicio"
echo "============================================"
systemctl status $SERVICE_NAME --no-pager || true

echo ""
echo "============================================"
echo "✅ Instalación Completada"
echo "============================================"
echo ""
echo "Comandos útiles:"
echo "  - Ver estado:        sudo systemctl status $SERVICE_NAME"
echo "  - Ver logs:          sudo journalctl -u $SERVICE_NAME -f"
echo "  - Reiniciar:         sudo systemctl restart $SERVICE_NAME"
echo "  - Detener:           sudo systemctl stop $SERVICE_NAME"
echo "  - Deshabilitar:      sudo systemctl disable $SERVICE_NAME"
echo ""
echo "Gestión de logs:"
echo "  - Ver logs tiempo real:    sudo journalctl -u $SERVICE_NAME -f"
echo "  - Ver últimas 100 líneas:  sudo journalctl -u $SERVICE_NAME -n 100"
echo "  - Ver logs desde hoy:      sudo journalctl -u $SERVICE_NAME --since today"
echo "  - Ver uso de disco:        sudo journalctl --disk-usage"
echo "  - Limpiar logs antiguos:   sudo journalctl --vacuum-time=7d"
echo ""
echo "Configuración de logs:"
echo "  - Máximo 100MB de logs persistentes"
echo "  - Se mantienen logs de máximo 1 mes"
echo "  - Rotación automática semanal"
echo ""
