"""Runs full Patram 1.5 on a rented 24 GB GPU, with no public web address.
In: pages on this PC. Out: Patram's answers, saved in cache/patram, and results/phase0.json.
Needs: `modal setup`, a Modal secret named `huggingface` holding HF_TOKEN, and scripts/fetch_card.py already run.
  modal run deploy/modal_app.py::download     once: puts the 16 GB of weights on a Modal volume (no GPU)
  modal run deploy/modal_app.py::smoke        one page, prints what Patram said
  modal run deploy/modal_app.py::phase0       all Phase 0 pages, then the Gate 0 report
The server settings copy vllm_patch/launch_vllm.sh from the model repository."""
import subprocess, sys, time
import modal

REPO, REVISION = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
SITE = "/usr/local/lib/python3.12/dist-packages/vllm"
app = modal.App("shuddhipatram")
weights = modal.Volume.from_name("patram-weights", create_if_missing=True)
image = (modal.Image.from_registry("vllm/vllm-openai:v0.30.0").entrypoint([])
         .add_local_dir("third_party/patram_card/vllm_patch", "/patram_patch", copy=True)
         .run_commands(f"cp /patram_patch/patram15_vllm0.30.0_patched.py {SITE}/model_executor/models/patram15.py",
                       "python3 /patram_patch/register_arch.py"))
light = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub")


@app.function(image=light, volumes={"/weights": weights}, secrets=[modal.Secret.from_name("huggingface")], timeout=3600)
def download():
    from huggingface_hub import snapshot_download
    snapshot_download(REPO, revision=REVISION, local_dir="/weights/patram", ignore_patterns=["examples/assets/*"])
    weights.commit()
    print("weights ready")


@app.cls(image=image, gpu="A10G", volumes={"/weights": weights}, timeout=900, startup_timeout=1200,
         scaledown_window=120, max_containers=1)
@modal.concurrent(max_inputs=8)
class Server:
    @modal.enter()
    def start(self):
        import urllib.request
        self.p = subprocess.Popen(
            ["vllm", "serve", "/weights/patram", "--served-model-name", "patram", "--host", "127.0.0.1", "--port", "8000",
             "--dtype", "bfloat16", "--max-model-len", "32768", "--gpu-memory-utilization", "0.90",
             "--limit-mm-per-prompt", '{"image": 5, "video": 0}',
             "--chat-template", "/patram_patch/chat_template_trained.jinja", "--trust-remote-code"])
        while True:
            if self.p.poll() is not None:
                raise RuntimeError(f"vLLM stopped with code {self.p.returncode}")
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5)
                return
            except OSError:
                time.sleep(3)

    @modal.method()
    def chat(self, body: dict):
        import json, urllib.error, urllib.request
        r = urllib.request.Request("http://127.0.0.1:8000/v1/chat/completions", json.dumps(body).encode(),
                                   {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=800) as f:
                return f.status, f.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    @modal.exit()
    def stop(self):
        self.p.terminate()


def _setup():
    import json
    from pathlib import Path
    sys.path[:0] = [".", "src"]
    from shuddhi.patram import Patram
    server = Server()
    prompts = json.loads(Path("configs/prompts.json").read_text(encoding="utf-8"))
    return Patram(post=lambda body: server.chat.remote(body)), prompts


@app.local_entrypoint()
def smoke(page: str = "data/phase0/dev/000.jpg"):
    from pathlib import Path
    reader, prompts = _setup()
    a = reader.read(Path(page).read_bytes(), prompts["page_parse"])
    print(a["text"][:3000])
    print("seconds", a["seconds"], "| logprobs", bool(a["logprobs"]), "| finish", a["finish_reason"], "| usage", a["usage"])


@app.local_entrypoint()
def phase0(real: str = ""):
    reader, prompts = _setup()
    from bench import phase0 as p
    p.save(p.run(reader, "data/phase0", prompts, real=real or None), "results/phase0.json")
