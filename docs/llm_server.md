# LLM serving on the office server (vLLM)

The Phase 1 runs used Ollama on the Mac. On the office server the same models are served with vLLM, started by `deploy/vllm/docker-compose.yaml`. All commands are run from the repository root.

## Services

| Service | Model | Served model name | GPU memory limit | Started by |
|---|---|---|---|---|
| `qwen-7b` | `Qwen/Qwen2.5-7B-Instruct`, bfloat16, 16,384-token context | `qwen2.5-7b-vllm-ctx16k` | 0.16 of the GPU (about 23 GB) | default |
| `bge-m3` | `BAAI/bge-m3` | `bge-m3` | 0.03 (about 4 GB) | default |
| `qwen-14b` | `Qwen/Qwen2.5-14B-Instruct`, bfloat16, 16,384-token context | `qwen2.5-14b-vllm-ctx16k` | 0.27 (about 39 GB) | `--profile indexing` |
| `gateway` | nginx | | none | default |

The vLLM containers are not published on the host. The gateway is the only entry point and listens on `127.0.0.1` only:

| Endpoint | Chat model | Embeddings | Config file |
|---|---|---|---|
| `http://127.0.0.1:8210/v1` | `qwen-7b` | `bge-m3` | `configs/llm/vllm_qwen2.5_7b.yaml` |
| `http://127.0.0.1:8211/v1` | `qwen-14b` | `bge-m3` | `configs/llm/vllm_qwen2.5_14b.yaml` |

**Why a gateway.** The project code sends chat and embedding requests to one base URL, which works with Ollama because one Ollama endpoint serves several models. A vLLM process serves one model. The gateway sends `/v1/embeddings` to `bge-m3` and every other request to the chat model, so the code needs no change.

## Commands

```bash
nvidia-smi                                                                      # check free GPU memory first
docker compose -f deploy/vllm/docker-compose.yaml up -d                        # 7B + embeddings + gateway
docker compose -f deploy/vllm/docker-compose.yaml --profile indexing up -d     # also the 14B model
docker compose -f deploy/vllm/docker-compose.yaml ps                           # wait for "healthy"
docker compose -f deploy/vllm/docker-compose.yaml logs -f qwen-7b
docker compose -f deploy/vllm/docker-compose.yaml --profile indexing down      # stop everything, free the GPU memory
```

The first start downloads the weights into `models/huggingface/` (git-ignored): about 15 GB for the 7B model, 2 GB for bge-m3 and 30 GB for the 14B model. After that a start takes a few minutes.

The containers do not restart by themselves after a reboot (`restart: "no"`), because the GPU is shared. Stop them when they are not needed.

## Differences from the Ollama setup

These differences mean that results from the two backends must not be combined in one comparison. Every representation of an experiment has to run on the same backend.

| | Ollama (Mac) | vLLM (server) |
|---|---|---|
| Weights of the 7B and 14B models | 4-bit GGUF quantization (Q4_K_M) | original bfloat16 weights |
| Model name in configs and run ids | `qwen2.5-7b-ctx16k` | `qwen2.5-7b-vllm-ctx16k` |
| Sampling defaults | Ollama defaults | vLLM defaults (`--generation-config=vllm`); the model's own `generation_config.json` (repetition penalty 1.05, top-p 0.8, top-k 20) is not applied |
| Embedding weights | bge-m3 as packaged by Ollama | `BAAI/bge-m3` from Hugging Face |

The served model names differ on purpose. The response cache (`.cache/llm_cache.sqlite`) is keyed by the model name, so an answer from one backend is never returned for the other.

The model revisions are pinned in the compose file. The 14B revision is pinned after its first download.

## Checks made on 2026-11-25

- Chat through the gateway returns valid JSON, and the same request sent twice without the cache returns the same text (temperature 0, seed 0).
- Embeddings: the 625 chunks of corpus `hcmc_district1_v3_p2_text_v2` were embedded again with vLLM and compared with the stored embeddings made by Ollama. Cosine similarity per chunk: minimum 0.999806, mean 0.999987. For 20 benchmark questions, the top-30 chunks retrieved from the stored embeddings and from the vLLM embeddings share 29 or 30 chunks (mean 29.9). The stored corpus can therefore be queried with vLLM embeddings, but the retrieved set is not guaranteed to be identical to the Ollama one.
- GPU memory in use: 21.1 GB (`qwen-7b`) and 2.6 GB (`bge-m3`).
- The 14B service is defined but has not been started or downloaded.

## Access

The endpoints have no API key. They are reachable only from the server itself (`127.0.0.1`), which includes other users logged in to the server.
