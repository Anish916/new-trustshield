"""Production WSGI entry point using Waitress (Windows-compatible).

Usage:
    python wsgi.py

Environment variables:
    WSGI_HOST       - Host to bind (default: 0.0.0.0)
    WSGI_PORT       - Port to bind (default: 5000)
    WSGI_THREADS    - Number of worker threads (default: 8)
"""
import os
import logging

# Configure logging before importing app
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
    ]
)
logger = logging.getLogger('wsgi')

from app import app


def serve():
    from waitress import serve as waitress_serve

    host = os.getenv('WSGI_HOST', '0.0.0.0')
    port = int(os.getenv('WSGI_PORT', '5000'))
    threads = int(os.getenv('WSGI_THREADS', '8'))

    logger.info(f'Starting CRMPro production server on {host}:{port} with {threads} threads')
    logger.info('Press Ctrl+C to stop the server')

    waitress_serve(
        app,
        host=host,
        port=port,
        threads=threads,
        channel_timeout=120,
        recv_bytes=65536,
        send_bytes=65536,
        connection_limit=1000,
        cleanup_interval=30,
        url_scheme='http',
    )


if __name__ == '__main__':
    serve()
