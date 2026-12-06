"""CPU embedding endpoint for bge-m3, OpenAI-compatible (POST /v1/embeddings).

Why: the project's GPU containers cannot start while the NVIDIA driver and library
versions on the server disagree (found 2026-12-06). This serves bge-m3 on the CPU so
that corpus embeddings and M1 retrieval can go on. It is not part of the library:
it runs with its own dependencies, so the project environment does not change.

Run (from the repository root; only cached packages and local weights are used):
    CUDA_VISIBLE_DEVICES= uv run --offline --no-project \
        --with torch==2.8.0 --with transformers==4.57.6 \
        python deploy/embeddings_cpu/serve.py --port 8212 --threads 16

Embedding: the dense CLS vector of the last hidden state, L2-normalised, as vLLM serves
bge-m3. Inputs longer than 8,192 tokens are truncated. Weights come from the project's
models/huggingface copy, or else the local Hugging Face cache; nothing is downloaded.
The model is served under the name given by --served-model-name (default bge-m3-cpu),
so caches and manifests show the backend.
"""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ["CUDA_VISIBLE_DEVICES"] = ""

import torch  # noqa: E402
from transformers import AutoModel, AutoTokenizer  # noqa: E402

MODEL_REPO_DIR = "models--BAAI--bge-m3"
WEIGHT_FILES = ("model.safetensors", "pytorch_model.bin")
MAX_TOKENS = 8192
BATCH_SIZE = 16


def local_snapshot(roots: list[Path]) -> Path:
    """Return a local bge-m3 snapshot directory with weights, from the first root that has one.

    Raises:
        FileNotFoundError: If no root holds the weights (nothing is downloaded).
    """
    for root in roots:
        snapshots = root / MODEL_REPO_DIR / "snapshots"
        for snapshot in sorted(snapshots.glob("*")) if snapshots.exists() else []:
            if (snapshot / "config.json").exists() and any(
                (snapshot / name).exists() for name in WEIGHT_FILES
            ):
                return snapshot
    raise FileNotFoundError(f"No local bge-m3 weights under {roots}; nothing is downloaded.")


class Embedder:
    """bge-m3 on the CPU: dense CLS embeddings, L2-normalised."""

    def __init__(self, snapshot: Path, threads: int) -> None:
        """Load the tokenizer and model and limit the CPU threads."""
        torch.set_num_threads(threads)
        self.tokenizer = AutoTokenizer.from_pretrained(snapshot)
        self.model = AutoModel.from_pretrained(snapshot).eval()
        self.lock = threading.Lock()

    def embed(self, texts: list[str]) -> tuple[list[list[float]], int]:
        """Return one embedding per text and the number of input tokens."""
        vectors: list[list[float]] = []
        tokens = 0
        with self.lock, torch.inference_mode():
            for start in range(0, len(texts), BATCH_SIZE):
                batch = self.tokenizer(
                    texts[start : start + BATCH_SIZE],
                    padding=True,
                    truncation=True,
                    max_length=MAX_TOKENS,
                    return_tensors="pt",
                )
                tokens += int(batch["attention_mask"].sum())
                output = self.model(**batch).last_hidden_state[:, 0]
                vectors += torch.nn.functional.normalize(output, p=2, dim=-1).tolist()
        return vectors, tokens


def make_handler(embedder: Embedder, served_name: str) -> type[BaseHTTPRequestHandler]:
    """Return the request handler for the given embedder."""

    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status: int, payload: object) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path.rstrip("/") == "/v1/models":
                self.send_json(
                    200, {"object": "list", "data": [{"id": served_name, "object": "model"}]}
                )
            else:
                self.send_json(404, {"error": {"message": "not found"}})

        def do_POST(self) -> None:  # noqa: N802
            if self.path.rstrip("/") != "/v1/embeddings":
                self.send_json(404, {"error": {"message": "not found"}})
                return
            request = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if request.get("model") != served_name:
                self.send_json(400, {"error": {"message": f"model must be {served_name}"}})
                return
            texts = request.get("input")
            texts = [texts] if isinstance(texts, str) else texts
            if not isinstance(texts, list) or not all(isinstance(t, str) for t in texts):
                self.send_json(400, {"error": {"message": "input must be a string or strings"}})
                return
            vectors, tokens = embedder.embed(texts)
            self.send_json(
                200,
                {
                    "object": "list",
                    "model": served_name,
                    "data": [
                        {"object": "embedding", "index": i, "embedding": vector}
                        for i, vector in enumerate(vectors)
                    ],
                    "usage": {"prompt_tokens": tokens, "total_tokens": tokens},
                },
            )

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            pass

    return Handler


def main() -> None:
    """Parse arguments, load the model and serve until interrupted."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8212)
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--served-model-name", default="bge-m3-cpu")
    arguments = parser.parse_args()
    project_models = Path(__file__).resolve().parents[2] / "models" / "huggingface" / "hub"
    hf_cache = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    snapshot = local_snapshot([project_models, hf_cache])
    started = time.time()
    embedder = Embedder(snapshot, arguments.threads)
    print(
        f"Loaded {snapshot} in {time.time() - started:.1f} s; {arguments.threads} threads",
        flush=True,
    )
    server = ThreadingHTTPServer(
        (arguments.host, arguments.port), make_handler(embedder, arguments.served_model_name)
    )
    print(
        f"Serving {arguments.served_model_name} on http://{arguments.host}:{arguments.port}/v1",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
