#!/bin/bash

# VPS Monitor Dashboard - Automated Deployment Script
# Run this script on your Debian server to deploy the application

set -e  # Exit on any error

echo "🚀 VPS Monitor Dashboard - Automated Deployment"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
APP_USER="vpsmonitor"
APP_DIR="/home/$APP_USER/vps_detect"
DOMAIN_NAME="${1:-yourdomain.com}"  # Pass domain as first argument

echo -e "${YELLOW}Domain: $DOMAIN_NAME${NC}"
echo ""

# Function to print status
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root for security reasons"
   echo "Please run as a regular user with sudo privileges"
   exit 1
fi

# Update system
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y
print_status "System updated"

# Install required packages
echo "📦 Installing required packages..."
sudo apt install -y python3 python3-pip python3-venv git nginx certbot python3-certbot-nginx htop curl wget unzip ufw
print_status "Packages installed"

# Create application user if doesn't exist
if ! id "$APP_USER" &>/dev/null; then
    echo "👤 Creating application user..."
    sudo adduser --disabled-password --gecos "" $APP_USER
    sudo usermod -aG sudo $APP_USER
    print_status "User $APP_USER created"
else
    print_status "User $APP_USER already exists"
fi

# Create application directory
echo "📁 Setting up application directory..."
sudo mkdir -p $APP_DIR
sudo chown $APP_USER:$APP_USER $APP_DIR
print_status "Application directory created"

# Setup Python environment
echo "🐍 Setting up Python environment..."
sudo -u $APP_USER python3 -m venv $APP_DIR/venv
sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip
print_status "Python virtual environment created"

# Install Python dependencies
echo "📦 Installing Python dependencies..."
sudo -u $APP_USER $APP_DIR/venv/bin/pip install flask requests beautifulsoup4 lxml gunicorn
print_status "Python dependencies installed"

# Create systemd service
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/vpsmonitor.service > /dev/null <<EOF
[Unit]
Description=VPS Monitor Dashboard
After=network.target

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
Environment="PATH=$APP_DIR/venv/bin"
ExecStart=$APP_DIR/venv/bin/gunicorn -c gunicorn.conf.py app_production:app
ExecReload=/bin/kill -s HUP \$MAINPID
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
print_status "Systemd service created"

# Create Nginx configuration
echo "🌐 Configuring Nginx..."
sudo tee /etc/nginx/sites-available/vpsmonitor > /dev/null <<EOF
server {
    listen 80;
    server_name $DOMAIN_NAME www.$DOMAIN_NAME;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_redirect off;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline' cdnjs.cloudflare.com" always;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied expired no-cache no-store private must-revalidate auth;
    gzip_types text/plain text/css text/xml text/javascript application/x-javascript application/xml+rss application/json;
}
EOF

# Enable site
sudo ln -sf /etc/nginx/sites-available/vpsmonitor /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
print_status "Nginx configured"

# Configure firewall
echo "🔥 Configuring firewall..."
sudo ufw --force enable
sudo ufw allow ssh
sudo ufw allow 'Nginx Full'
print_status "Firewall configured"

# Create log rotation
echo "📝 Setting up log rotation..."
sudo tee /etc/logrotate.d/vpsmonitor > /dev/null <<EOF
$APP_DIR/*.log {
    daily
    missingok
    rotate 14
    compress
    notifempty
    create 644 $APP_USER $APP_USER
}
EOF
print_status "Log rotation configured"

# Create backup script
echo "💾 Creating backup script..."
sudo -u $APP_USER tee $APP_DIR/backup.sh > /dev/null <<'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/vpsmonitor/backups"
APP_DIR="/home/vpsmonitor/vps_detect"

mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/vpsmonitor_$DATE.tar.gz $APP_DIR

# Keep only last 7 backups
find $BACKUP_DIR -name "vpsmonitor_*.tar.gz" -mtime +7 -delete
EOF

sudo chmod +x $APP_DIR/backup.sh
print_status "Backup script created"

echo ""
echo "🎉 Deployment completed successfully!"
echo ""
echo "Next steps:"
echo "1. Upload your application files to: $APP_DIR"
echo "2. Configure your domain's DNS to point to this server"
echo "3. Run: sudo systemctl start vpsmonitor"
echo "4. Run: sudo systemctl enable vpsmonitor"
echo "5. Install SSL certificate: sudo certbot --nginx -d $DOMAIN_NAME -d www.$DOMAIN_NAME"
echo ""
echo "Useful commands:"
echo "- Check status: sudo systemctl status vpsmonitor"
echo "- View logs: sudo journalctl -u vpsmonitor -f"
echo "- Restart app: sudo systemctl restart vpsmonitor"
echo ""
echo "Your dashboard will be available at: https://$DOMAIN_NAME"
