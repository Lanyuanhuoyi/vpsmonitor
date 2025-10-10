# Gunicorn configuration file for VPS Monitor Dashboard

# Server socket
bind = "127.0.0.1:5000"
backlog = 2048

# Worker processes
workers = 2
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2

# Restart workers after this many requests, to prevent memory leaks
max_requests = 1000
max_requests_jitter = 100

# Load application code before the worker processes are forked
preload_app = True

# Logging
accesslog = "/home/vpsmonitor/vps_detect/access.log"
errorlog = "/home/vpsmonitor/vps_detect/error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "vpsmonitor"

# Daemon mode
daemon = False

# User and group to run as
user = "vpsmonitor"
group = "vpsmonitor"

# Temp directory
tmp_upload_dir = None

# SSL (if needed in future)
# keyfile = "/path/to/keyfile"
# certfile = "/path/to/certfile"
