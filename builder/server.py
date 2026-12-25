import http.server
import sys
import threading
import time
from pathlib import Path
from typing import Any

from builder.config import (
    DATA_DIR,
    NOTES_DIR,
    OUT_DIR,
    ROOT_DIR,
    STATIC_DIR,
    STATIC_ROOT_DIR,
    TEMPLATES_DIR,
)
from builder.log import BuildError, bold, cyan, dim, error, timestamp
from builder.renderer import build

PORT = 8082
WATCH_DIRS: list[Path] = [NOTES_DIR, DATA_DIR, TEMPLATES_DIR, STATIC_DIR, STATIC_ROOT_DIR]


def snapshot() -> dict[Path, float]:
    files: dict[Path, float] = {}
    for directory in WATCH_DIRS:
        for p in directory.rglob('*'):
            # Skip hidden files (.DS_Store, editor swap files) and backups
            if any(part.startswith('.') for part in p.relative_to(directory).parts) or p.name.endswith('~'):
                continue
            try:
                if p.is_file():
                    files[p] = p.stat().st_mtime
            except OSError:
                pass
    return files


def describe_changes(before: dict[Path, float], after: dict[Path, float]) -> str:
    changed = sorted(
        p.relative_to(ROOT_DIR).as_posix()
        for p in before.keys() | after.keys()
        if before.get(p) != after.get(p)
    )
    if len(changed) == 1:
        return changed[0]
    return f'{changed[0]} {dim(f"and {len(changed) - 1} more")}'


def describe_exception(e: Exception) -> str:
    location = ''
    filename = getattr(e, 'filename', None)
    lineno = getattr(e, 'lineno', None)
    if filename and lineno:
        location = f' ({Path(filename).resolve().relative_to(ROOT_DIR, walk_up=True)}:{lineno})'
    return f'{type(e).__name__}: {e}{location}'


def safe_build(verbose: bool) -> None:
    try:
        build(dev=True, verbose=verbose)
    except BuildError as e:
        error(e)
    except Exception as e:
        error(describe_exception(e))


def create_server(directory: Path, port: int) -> http.server.ThreadingHTTPServer:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(directory), **kwargs)

        def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
            # Serve the site's own 404 page, as GitHub Pages does, instead of Python's default error page
            not_found = Path(self.directory) / '404.html'
            if code != 404 or not not_found.is_file():
                super().send_error(code, message, explain)
                return
            body = not_found.read_bytes()
            self.send_response(404)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            # Suppress normal server logs to keep rebuild console clean
            pass

    return http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler)


def watch_and_serve() -> None:
    safe_build(verbose=True)

    try:
        server = create_server(OUT_DIR, PORT)
    except OSError as e:
        error(f'Could not start server on port {PORT}: {e.strerror}\nIs another dev server already running?')
        sys.exit(1)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    watched = ' '.join(f'{d.name}/' for d in WATCH_DIRS)
    print()
    print(f'  {cyan("➜")} {bold("Local:")}     {cyan(f"http://localhost:{PORT}/")}', flush=True)
    print(f'  {dim("➜")} {dim("Watching:")}  {dim(watched)}', flush=True)
    print(f'  {dim("➜")} {dim("Press Ctrl+C to stop")}', flush=True)
    print()

    files = snapshot()
    try:
        while True:
            time.sleep(0.5)
            current = snapshot()
            if current != files:
                print(f'{timestamp()} {describe_changes(files, current)}', flush=True)
                safe_build(verbose=False)
                files = current
    except KeyboardInterrupt:
        print(f'\n{dim("Stopped dev server.")}', flush=True)
