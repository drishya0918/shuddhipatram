"""Fetches only the small gated files we must read before serving Patram: example prompts, launch script, image settings.
In: your saved Hugging Face login. Out: third_party/patram_card/ (not committed). No model weights are downloaded."""
from huggingface_hub import snapshot_download
import sys; sys.path.insert(0, "src")
from shuddhi.patram import REVISION
print(snapshot_download("bharatgenai/Patram1.5-7B", revision=REVISION, local_dir="third_party/patram_card",
                        allow_patterns=["README.md", "vllm_patch/*", "examples/*.py", "*config*.json", "*.jinja", "*_patram15.py", "LICENSE", "NOTICE"]))
