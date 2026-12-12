import os
import subprocess
import threading
from collections.abc import Iterator
from io import BufferedReader, BufferedWriter
from pathlib import Path
from typing import cast

from django.http import HttpRequest, StreamingHttpResponse

CHUNK_SIZE: int = 64 * 1024
FORWARDED_HEADERS: frozenset[str] = frozenset({"content-type", "cache-control", "expires", "pragma"})


def build_environ(request: HttpRequest, project_root: Path, path_info: str, remote_user: str | None) -> dict[str, str]:
    environ: dict[str, str] = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "GIT_PROJECT_ROOT": str(project_root),
        "GIT_HTTP_EXPORT_ALL": "1",
        "PATH_INFO": path_info,
        "REQUEST_METHOD": request.method or "GET",
        "QUERY_STRING": request.META.get("QUERY_STRING", ""),
        "CONTENT_TYPE": request.META.get("CONTENT_TYPE", ""),
        "REMOTE_ADDR": request.META.get("REMOTE_ADDR", ""),
    }
    for key in ("CONTENT_LENGTH", "HTTP_CONTENT_ENCODING", "HTTP_GIT_PROTOCOL"):
        value: str = request.META.get(key, "")
        if value:
            environ[key] = value
    if remote_user is not None:
        environ["REMOTE_USER"] = remote_user  # sans lui, git refuse les pushs
    return environ


def iter_request_body(request: HttpRequest) -> Iterator[bytes]:
    source = request.META["wsgi.input"]
    raw_length: str = request.META.get("CONTENT_LENGTH", "")
    remaining: int | None = int(raw_length) if raw_length.isdigit() else None
    while remaining is None or remaining > 0:
        size: int = CHUNK_SIZE if remaining is None else min(CHUNK_SIZE, remaining)
        chunk: bytes = source.read(size)
        if not chunk:
            return
        if remaining is not None:
            remaining -= len(chunk)
        yield chunk


def feed_stdin(chunks: Iterator[bytes], stdin: BufferedWriter) -> None:
    try:
        for chunk in chunks:
            stdin.write(chunk)
    except OSError:
        pass  
    finally:
        try:
            stdin.close()
        except OSError:
            pass


def read_cgi_headers(stdout: BufferedReader) -> tuple[int, dict[str, str]]:
    status: int = 200
    headers: dict[str, str] = {}
    received_any: bool = False
    while True:
        line: bytes = stdout.readline()
        if line in (b"", b"\r\n", b"\n"):
            break
        received_any = True
        name, _, value = line.decode("latin-1").partition(":")
        if name.strip().lower() == "status":
            status = int(value.split()[0])
        elif name.strip().lower() in FORWARDED_HEADERS:
            headers[name.strip()] = value.strip()
    return (status, headers) if received_any else (500, {})


def iter_output(process: subprocess.Popen[bytes], stdout: BufferedReader) -> Iterator[bytes]:
    try:
        while chunk := stdout.read1(CHUNK_SIZE):
            yield chunk
    finally:
        stdout.close()
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def run_http_backend(request: HttpRequest, environ: dict[str, str]) -> StreamingHttpResponse:
    process: subprocess.Popen[bytes] = subprocess.Popen(
        ["git", "http-backend"],
        env=environ,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )  # stderr hérité : les erreurs de git apparaissent dans `dc logs backend`
    stdin = cast(BufferedWriter, process.stdin)
    stdout = cast(BufferedReader, process.stdout)
    if request.method == "POST":
        threading.Thread(
            target=feed_stdin, args=(iter_request_body(request), stdin), daemon=True
        ).start()
    else:
        stdin.close()
    status, headers = read_cgi_headers(stdout)
    response = StreamingHttpResponse(iter_output(process, stdout), status=status)
    for name, value in headers.items():
        response[name] = value
    return response