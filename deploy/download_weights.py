"""Copies Patram's weights (about 16 GB) from Hugging Face to a Modal volume. Run once. Uses no GPU.
Kept apart from modal_app.py because Modal refuses a whole app that mentions a GPU until a payment method is added.
In: a Modal secret named `huggingface` holding HF_TOKEN. Out: the volume `patram-weights`.
  modal run deploy/download_weights.py"""
import modal

app = modal.App("shuddhipatram-weights")
weights = modal.Volume.from_name("patram-weights", create_if_missing=True)
light = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub")


@app.function(image=light, volumes={"/weights": weights}, secrets=[modal.Secret.from_name("huggingface")], timeout=3600)
def download():
    from huggingface_hub import snapshot_download
    snapshot_download("bharatgenai/Patram1.5-7B", revision="02bef1fe7f87ee19288aacca852a7314567e3d96",
                      local_dir="/weights/patram", ignore_patterns=["examples/assets/*"])
    weights.commit()
    print("weights ready")
