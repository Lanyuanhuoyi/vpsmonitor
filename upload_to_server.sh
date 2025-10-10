#!/bin/bash

# File Upload Script for VPS Monitor Dashboard
# Usage: ./upload_to_server.sh your-server-ip yourdomain.com

set -e

# Configuration
SERVER_IP="${1:-YOUR_SERVER_IP}"
DOMAIN_NAME="${2:-yourdomain.com}"
SERVER_USER="vpsmonitor"
APP_DIR="/home/$SERVER_USER/vps_detect"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

echo "📤 VPS Monitor Dashboard - File Upload"
echo "======================================"
echo ""

if [ "$SERVER_IP" = "YOUR_SERVER_IP" ]; then
    print_error "Please provide your server IP address"
    echo "Usage: ./upload_to_server.sh YOUR_SERVER_IP yourdomain.com"
    exit 1
fi

echo "Server IP: $SERVER_IP"
echo "Domain: $DOMAIN_NAME"
echo "Target directory: $APP_DIR"
echo ""

# Check if SSH key exists
if [ ! -f ~/.ssh/id_rsa ]; then
    print_warning "SSH key not found. You may need to enter password multiple times."
    echo "Consider setting up SSH key authentication for easier deployment."
    echo ""
fi

# Create remote directory
echo "📁 Creating remote directory..."
ssh $SERVER_USER@$SERVER_IP "mkdir -p $APP_DIR"
print_status "Remote directory created"

# Upload application files
echo "📤 Uploading application files..."

# Upload main application files
scp app_production.py $SERVER_USER@$SERVER_IP:$APP_DIR/app_production.py
scp requirements.txt $SERVER_USER@$SERVER_IP:$APP_DIR/requirements.txt
scp gunicorn.conf.py $SERVER_USER@$SERVER_IP:$APP_DIR/gunicorn.conf.py

# Upload templates directory
scp -r templates/ $SERVER_USER@$SERVER_IP:$APP_DIR/

# Upload static files if they exist
if [ -d "static" ]; then
    scp -r static/ $SERVER_USER@$SERVER_IP:$APP_DIR/
fi

print_status "Application files uploaded"

# Set correct permissions
echo "🔐 Setting file permissions..."
ssh $SERVER_USER@$SERVER_IP "chmod +x $APP_DIR/*.py && chmod +x $APP_DIR/backup.sh"
print_status "Permissions set"

# Install Python dependencies
echo "📦 Installing Python dependencies on server..."
ssh $SERVER_USER@$SERVER_IP "cd $APP_DIR && source venv/bin/activate && pip install -r requirements.txt"
print_status "Dependencies installed"

# Start the service
echo "🚀 Starting VPS Monitor service..."
ssh $SERVER_USER@$SERVER_IP "sudo systemctl start vpsmonitor && sudo systemctl enable vpsmonitor"
print_status "Service started and enabled"

# Check service status
echo "📊 Checking service status..."
ssh $SERVER_USER@$SERVER_IP "sudo systemctl status vpsmonitor --no-pager -l"

echo ""
echo "🎉 Upload and deployment completed!"
echo ""
echo "Next steps:"
echo "1. Configure DNS: Point $DOMAIN_NAME to $SERVER_IP"
echo "2. Install SSL certificate:"
echo "   ssh $SERVER_USER@$SERVER_IP"
echo "   sudo certbot --nginx -d $DOMAIN_NAME -d www.$DOMAIN_NAME"
echo ""
echo "Your dashboard will be available at: https://$DOMAIN_NAME"
echo ""
echo "Useful commands:"
echo "- Check logs: ssh $SERVER_USER@$SERVER_IP 'sudo journalctl -u vpsmonitor -f'"
echo "- Restart service: ssh $SERVER_USER@$SERVER_IP 'sudo systemctl restart vpsmonitor'"
echo "- Check status: ssh $SERVER_USER@$SERVER_IP 'sudo systemctl status vpsmonitor'"
