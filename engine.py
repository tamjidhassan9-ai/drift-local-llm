"""Run one short-lived, offline llama.cpp process on the loopback interface."""

import json
import os
import socket
import subprocess
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".local"
BUILD = "b13171"
MODEL = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
MODEL_REV = "9217f5db79a29953eb74d5343926648285ec7e67"
HOST = "127.0.0.1"
PARAMS = {"temperature": 0, "seed": 17, "max_tokens": 8, "cache_prompt": False}
FLAGS = [
    "--offline", "--no-ui", "--no-agent", "--cors-origins", "localhost",
    "--no-cache-prompt", "--cache-ram", "0", "--parallel", "1", "--device", "none",
    "--ctx-size", "512", "--batch-size", "256", "--ubatch-size", "128",
    "--no-context-shift", "--verbosity", "2",
]


def executable():
    name = "llama-server.exe" if os.name == "nt" else "llama-server"
    return next((CACHE / f"llama-{BUILD}").rglob(name), None)


def request(port, path, body=None):
    conn = HTTPConnection(HOST, port, timeout=120)
    try:
        if body is None:
            conn.request("GET", path)
        else:
            conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read())
        if response.status != 200:
            raise RuntimeError(f"llama.cpp HTTP {response.status}: {data}")
        return data
    finally:
        conn.close()


@contextmanager
def server(threads):
    binary = executable()
    if not binary or not (CACHE / MODEL).is_file():
        raise FileNotFoundError("Run python prepare.py to fetch the pinned model and runtime.")
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    args = [str(binary), "--model", str(CACHE / MODEL), "--alias", MODEL,
            "--host", HOST, "--port", str(port), "--threads", str(threads),
            "--threads-batch", str(threads), *FLAGS]
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_ARG_")}
    proc = subprocess.Popen(args, cwd=binary.parent, env=env)
    try:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"llama-server exited with code {proc.returncode}")
            try:
                if request(port, "/health").get("status") == "ok":
                    break
            except (OSError, RuntimeError):
                pass  # HTTP 503 while weights are being loaded
            time.sleep(0.2)
        else:
            raise TimeoutError("llama-server took over 120 s to load")
        yield port
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def predict(port, prompt):
    response = request(port, "/v1/chat/completions", {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        **PARAMS,
    })
    choice = response["choices"][0]
    return {
        "raw": choice["message"]["content"],
        "finish": choice["finish_reason"],
        "prompt_tokens": response["usage"]["prompt_tokens"],
        "output_tokens": response["usage"]["completion_tokens"],
    }
