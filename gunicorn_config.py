import multiprocessing
import os

# --- Basic settings ---
bind = "127.0.0.1:8000"  # Gunicorn will serve on this IP and port
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "1"))
preload_app = False
keepalive = 5
worker_class = "sync"
timeout = 120
graceful_timeout = 30
max_requests = 100
max_requests_jitter = 20

# --- Logging ---
accesslog = "-"
errorlog  = "-"
loglevel = "info"

# --- Process naming ---
proc_name = "gunicorn-convo"

limit_request_line = 8190
limit_request_fields = 100
limit_request_field_size = 8190
