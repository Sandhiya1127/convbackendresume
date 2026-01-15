# gunicorn_config.py
# ✅ Production-ready Gunicorn configuration for multi-worker AI app

import multiprocessing
import os

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Worker Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Number of workers (2-4x CPU cores for I/O bound apps)
workers = int(os.getenv("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2))

# Worker class (gevent for async I/O, sync for CPU-bound)
worker_class = "sync"  # Use "gevent" if you have async operations

# Threads per worker (for sync workers only)
threads = 2

# Worker timeout (CRITICAL: Set higher for LLM operations)
timeout = 120  # 2 minutes

# Graceful timeout (time to finish in-flight requests)
graceful_timeout = 30

# Keep-alive timeout
keepalive = 5

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Server Socket
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

bind = "0.0.0.0:8000"
backlog = 2048

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Worker Lifecycle
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Max requests per worker before restart (prevents memory leaks)
max_requests = 1000
max_requests_jitter = 50

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Logging
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

accesslog = "-"  # stdout
errorlog = "-"   # stderr
loglevel = "info"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Process Naming
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

proc_name = "genai-worker"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Server Mechanics
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Preload app (share code/memory across workers)
preload_app = True

# Reuse port (Linux 3.9+)
reuse_port = True

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Worker Hooks (for cleanup)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def on_starting(server):
    """Called just before the master process is initialized."""
    print("🚀 Gunicorn starting...")

def when_ready(server):
    """Called just after the server is started."""
    print(f"✅ Server ready with {workers} workers")

def on_exit(server):
    """Called just before exiting Gunicorn."""
    print("👋 Gunicorn shutting down...")

def worker_exit(server, worker):
    """Called when a worker exits."""
    print(f"⚠️ Worker {worker.pid} exited")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Security
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Limit request header size
limit_request_line = 4096
limit_request_fields = 100
limit_request_field_size = 8190

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Usage:
# gunicorn -c gunicorn_config.py your_project.wsgi:application
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━