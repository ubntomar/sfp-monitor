#!/bin/bash
# Script para actualizar el servicio existente a la nueva estructura
# Este script debe ejecutarse con sudo

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SERVICE_NAME="sfp-monitor"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
USER=$(whoami)

echo "============================================"
echo "Actualizador de Servicio: Monitor de SFP"
echo "============================================"
echo ""

# Verificar que se ejecuta con sudo
if [ "$EUID" -ne 0 ]; then
    echo "❌ Error: Este script debe ejecutarse con sudo"
    echo "Ejecuta: sudo $0"
    exit 1
fi

# Verificar que existe monitor.py en la nueva ubicación
if [ ! -f "$PROJECT_ROOT/src/monitor.py" ]; then
    echo "❌ Error: No se encontró monitor.py en $PROJECT_ROOT/src/"
    exit 1
fi

# Verificar que existe el archivo .env
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    echo "⚠️  Advertencia: No se encontró archivo .env en $PROJECT_ROOT"
    echo "   El servicio puede no funcionar correctamente sin este archivo"
fi

# Hacer ejecutable el script
chmod +x "$PROJECT_ROOT/src/monitor.py"

echo "⏸️  Deteniendo servicio actual..."
systemctl stop $SERVICE_NAME || true

echo "📝 Actualizando archivo de servicio systemd..."

# Crear archivo de servicio actualizado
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

echo "✅ Archivo de servicio actualizado: $SERVICE_FILE"
echo ""

# Recargar systemd
echo "🔄 Recargando systemd..."
systemctl daemon-reload

# Iniciar el servicio
echo "🚀 Iniciando servicio actualizado..."
systemctl start $SERVICE_NAME

# Esperar un momento
sleep 3

# Mostrar estado
echo ""
echo "============================================"
echo "📊 Estado del Servicio"
echo "============================================"
systemctl status $SERVICE_NAME --no-pager || true

echo ""
echo "============================================"
echo "✅ Actualización Completada"
echo "============================================"
echo ""
echo "El servicio ha sido actualizado para usar la nueva estructura:"
echo "  - Monitor: $PROJECT_ROOT/src/monitor.py"
echo "  - Config: $PROJECT_ROOT/config/config.json"
echo "  - Variables: $PROJECT_ROOT/.env"
echo ""
echo "Comandos útiles:"
echo "  - Ver logs:    sudo journalctl -u $SERVICE_NAME -f"
echo "  - Ver estado:  sudo systemctl status $SERVICE_NAME"
echo ""
