# VPS Monitor Dashboard - Deployment Guide

## 🚀 Deploy to US Debian Server with Custom Domain

This guide will help you deploy your VPS monitoring dashboard to a US-based Debian server and configure it with a custom domain name.

## Prerequisites

- A US-based Debian server (VPS)
- Root or sudo access to the server
- A domain name (purchased from a domain registrar)
- Basic knowledge of Linux command line

## Step 1: Server Preparation

### 1.1 Update System
```bash
sudo apt update && sudo apt upgrade -y
```

### 1.2 Install Required Packages
```bash
# Install Python and pip
sudo apt install python3 python3-pip python3-venv git nginx certbot python3-certbot-nginx -y

# Install additional tools
sudo apt install htop curl wget unzip -y
```

### 1.3 Create Application User
```bash
# Create a dedicated user for the application
sudo adduser vpsmonitor
sudo usermod -aG sudo vpsmonitor

# Switch to the new user
sudo su - vpsmonitor
```

## Step 2: Deploy Application

### 2.1 Upload Application Files
```bash
# Create application directory
mkdir -p /home/vpsmonitor/vps_detect
cd /home/vpsmonitor/vps_detect

# Option A: Upload files via SCP (from your local machine)
# scp -r d:/code/vps_detect/* vpsmonitor@your-server-ip:/home/vpsmonitor/vps_detect/

# Option B: Clone from Git (if you have a repository)
# git clone https://github.com/yourusername/vps_detect.git .
```

### 2.2 Set Up Python Environment
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install additional production packages
pip install gunicorn supervisor
```

### 2.3 Test Application
```bash
# Test the application locally
python app.py
# Should start on http://localhost:5000
# Press Ctrl+C to stop
```

## Step 3: Production Configuration

### 3.1 Create Gunicorn Configuration
```bash
# Create gunicorn config file
nano gunicorn.conf.py
```

Add the following content:
```python
bind = "127.0.0.1:5000"
workers = 2
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 100
preload_app = True
```

### 3.2 Create Systemd Service
```bash
sudo nano /etc/systemd/system/vpsmonitor.service
```

Add the following content:
```ini
[Unit]
Description=VPS Monitor Dashboard
After=network.target

[Service]
User=vpsmonitor
Group=vpsmonitor
WorkingDirectory=/home/vpsmonitor/vps_detect
Environment="PATH=/home/vpsmonitor/vps_detect/venv/bin"
ExecStart=/home/vpsmonitor/vps_detect/venv/bin/gunicorn -c gunicorn.conf.py app:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

### 3.3 Start and Enable Service
```bash
# Reload systemd and start service
sudo systemctl daemon-reload
sudo systemctl start vpsmonitor
sudo systemctl enable vpsmonitor

# Check status
sudo systemctl status vpsmonitor
```

## Step 4: Nginx Configuration

### 4.1 Create Nginx Site Configuration
```bash
sudo nano /etc/nginx/sites-available/vpsmonitor
```

Add the following content (replace `yourdomain.com` with your actual domain):
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # WebSocket support (if needed in future)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Static files (if any)
    location /static {
        alias /home/vpsmonitor/vps_detect/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied expired no-cache no-store private must-revalidate auth;
    gzip_types text/plain text/css text/xml text/javascript application/x-javascript application/xml+rss;
}
```

### 4.2 Enable Site and Restart Nginx
```bash
# Enable the site
sudo ln -s /etc/nginx/sites-available/vpsmonitor /etc/nginx/sites-enabled/

# Test nginx configuration
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx
```

## Step 5: Domain Configuration

### 5.1 DNS Settings
Configure your domain's DNS settings with your domain registrar:

**A Records:**
- `@` (root domain) → Your server's IP address
- `www` → Your server's IP address

**Example DNS Records:**
```
Type    Name    Value               TTL
A       @       123.456.789.123     300
A       www     123.456.789.123     300
```

### 5.2 Wait for DNS Propagation
```bash
# Check if DNS is propagated
nslookup yourdomain.com
dig yourdomain.com
```

## Step 6: SSL Certificate (HTTPS)

### 6.1 Install SSL Certificate with Let's Encrypt
```bash
# Install SSL certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Follow the prompts and choose to redirect HTTP to HTTPS
```

### 6.2 Set Up Auto-Renewal
```bash
# Test auto-renewal
sudo certbot renew --dry-run

# The renewal should be automatically configured via cron
sudo crontab -l | grep certbot
```

## Step 7: Firewall Configuration

### 7.1 Configure UFW Firewall
```bash
# Enable firewall
sudo ufw enable

# Allow SSH (important!)
sudo ufw allow ssh

# Allow HTTP and HTTPS
sudo ufw allow 'Nginx Full'

# Check status
sudo ufw status
```

## Step 8: Monitoring and Maintenance

### 8.1 Create Log Rotation
```bash
sudo nano /etc/logrotate.d/vpsmonitor
```

Add:
```
/home/vpsmonitor/vps_detect/*.log {
    daily
    missingok
    rotate 14
    compress
    notifempty
    create 644 vpsmonitor vpsmonitor
}
```

### 8.2 Create Backup Script
```bash
nano /home/vpsmonitor/backup.sh
```

Add:
```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/vpsmonitor/backups"
APP_DIR="/home/vpsmonitor/vps_detect"

mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/vpsmonitor_$DATE.tar.gz $APP_DIR

# Keep only last 7 backups
find $BACKUP_DIR -name "vpsmonitor_*.tar.gz" -mtime +7 -delete
```

Make executable:
```bash
chmod +x /home/vpsmonitor/backup.sh

# Add to crontab for daily backups
crontab -e
# Add: 0 2 * * * /home/vpsmonitor/backup.sh
```

## Step 9: Performance Optimization

### 9.1 Update Application for Production
Update your `app.py` to remove debug mode:

```python
if __name__ == '__main__':
    # Production settings
    app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)
```

### 9.2 Add Health Check Endpoint
Add to your `app.py`:
```python
@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})
```

## Step 10: Final Testing

### 10.1 Test Your Deployment
1. Visit `https://yourdomain.com` in your browser
2. Check that the VPS monitoring dashboard loads correctly
3. Verify that data updates every minute
4. Test the purchase links
5. Check mobile responsiveness

### 10.2 Monitor Logs
```bash
# Check application logs
sudo journalctl -u vpsmonitor -f

# Check nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

## Troubleshooting

### Common Issues:

1. **Service won't start:**
   ```bash
   sudo journalctl -u vpsmonitor -n 50
   ```

2. **Nginx 502 Bad Gateway:**
   - Check if the application is running on port 5000
   - Verify firewall settings

3. **SSL certificate issues:**
   ```bash
   sudo certbot certificates
   sudo certbot renew
   ```

4. **DNS not resolving:**
   - Wait for DNS propagation (can take up to 48 hours)
   - Check DNS settings with your registrar

## Security Best Practices

1. **Regular Updates:**
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

2. **Change SSH Port:**
   ```bash
   sudo nano /etc/ssh/sshd_config
   # Change Port 22 to something else
   sudo systemctl restart ssh
   ```

3. **Fail2Ban for SSH Protection:**
   ```bash
   sudo apt install fail2ban -y
   sudo systemctl enable fail2ban
   ```

4. **Regular Backups:**
   - Set up automated backups
   - Test restore procedures

## Maintenance Commands

```bash
# Restart application
sudo systemctl restart vpsmonitor

# View logs
sudo journalctl -u vpsmonitor -f

# Update application
cd /home/vpsmonitor/vps_detect
source venv/bin/activate
git pull  # if using git
sudo systemctl restart vpsmonitor

# Check system resources
htop
df -h
free -h
```

## Cost Estimation

**Monthly Costs:**
- VPS Server (2GB RAM, 1 CPU): $5-15/month
- Domain Name: $10-15/year
- SSL Certificate: Free (Let's Encrypt)

**Total: ~$5-15/month + domain cost**

## Conclusion

Your VPS monitoring dashboard is now deployed and accessible via your custom domain with HTTPS! The system will automatically monitor VPS availability and provide purchase links to users worldwide.

**Your live dashboard:** `https://yourdomain.com`

For any issues or updates, refer to the troubleshooting section or check the application logs.
