"""Runs full Patram 1.5 on Kaggle's two free T4 GPUs, using the model's own Transformers route.
In: a private dataset with manifest.json and images named by their hash. Any image and any prompt will do.
Out: /kaggle/working/answers/*.json, one file per answer, written as soon as it is ready, and run_info.json.
Needs: accelerator "GPU T4 x2", internet on, and a Kaggle secret HF_TOKEN attached to this notebook."""
import json, os, subprocess, sys, time, zipfile
from pathlib import Path

REPO = "bharatgenai/Patram1.5-7B"
OUT, WEIGHTS = Path("/kaggle/working/answers"), "/tmp/patram"      # /tmp: the weights must not become notebook output
STOP_AFTER = 8 * 3600                                             # finish cleanly before Kaggle ends the session


def run_jobs(manifest, folder, out, load, clock=time.time, stop_after=STOP_AFTER):
    """For each way of running Patram: load it, then answer every page not answered yet. `load(settings)` returns ask()."""
    out.mkdir(parents=True, exist_ok=True); start, info = clock(), []; packed = zipfile.ZipFile(folder / "images.bin") if (folder / "images.bin").exists() else None
    image = lambda name: packed.read(name) if packed else (folder / name).read_bytes()
    for n, settings in enumerate(manifest["settings"]):
        todo = [j for j in manifest["jobs"] if not (out / f"{j['keys'][n]}.json").exists()]
        if not todo: continue
        ask = load(settings)
        for j in todo:
            if clock() - start > stop_after:
                info.append("stopped at the time limit"); return info
            try:
                a = ask(image(j["image"]), j["prompt"], settings["max_tokens"])
            except Exception as e:                                # one bad page must not lose the others
                info.append(f"{j['image']} {settings['dtype']}: {type(e).__name__}: {e}"[:400]); print(info[-1], flush=True); continue
            a.update(key=j["keys"][n], image_sha256=j["image"].split(".")[0], prompt=j["prompt"], settings=settings)
            tmp = out / "part"; tmp.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8"); tmp.replace(out / f"{a['key']}.json")
            print(settings["dtype"], j["image"][:8], a["seconds"], "s", a["finish_reason"], a["usage"], flush=True)
        del ask
    return info


def make_loader(state):
    def load(settings):
        import gc, io, torch
        from PIL import Image
        from transformers import AutoModelForImageTextToText, AutoProcessor, LogitsProcessor, LogitsProcessorList
        state.pop("model", None); gc.collect(); torch.cuda.empty_cache()
        processor = AutoProcessor.from_pretrained(WEIGHTS, trust_remote_code=True)
        model = AutoModelForImageTextToText.from_pretrained(WEIGHTS, trust_remote_code=True, torch_dtype=getattr(torch, settings["dtype"]),
                                                            device_map="auto", max_memory={0: "10GiB", 1: "12GiB"}).eval()
        state["model"] = model; places = {str(v) for v in model.hf_device_map.values()}
        print(settings["dtype"], "loaded on", places, flush=True)
        assert not places & {"cpu", "disk"}, "part of the model did not fit on the GPUs"
        ends = model.generation_config.eos_token_id; ends = set(ends if isinstance(ends, list) else [ends])

        class Watch(LogitsProcessor):                              # keeps one number per token, not the whole vocabulary
            def __init__(self): self.best, self.bad = [], []
            def __call__(self, ids, scores):
                self.best.append(torch.log_softmax(scores[0].float(), -1).max()); self.bad.append(torch.isnan(scores).any()); return scores

        @torch.inference_mode()
        def ask(image, prompt, max_tokens):
            start, w = time.time(), Watch()
            text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}],
                                                           tokenize=False, add_generation_prompt=True)
            x = processor(text=text, images=[Image.open(io.BytesIO(image)).convert("RGB")], return_tensors="pt").to(model.device)
            ids = model.generate(**x, max_new_tokens=max_tokens, do_sample=False, temperature=None, logits_processor=LogitsProcessorList([w]))[0, x["input_ids"].shape[1]:]
            if torch.stack([b.to("cpu") for b in w.bad]).any(): raise FloatingPointError("NaN in the scores")
            ids = ids.tolist(); lp = torch.stack([b.to("cpu") for b in w.best]).tolist()
            return dict(text=processor.tokenizer.decode(ids, skip_special_tokens=True).strip(), finish_reason="stop" if ids[-1] in ends else "length",
                        logprobs=[[processor.tokenizer.decode([i]), round(p, 5)] for i, p in zip(ids, lp)], logprobs_note=None,
                        seconds=round(time.time() - start, 2), served_model=REPO, usage=dict(prompt_tokens=x["input_ids"].shape[1], completion_tokens=len(ids)))
        return ask
    return load


def main():
    folder = next(Path("/kaggle/input").rglob("manifest.json")).parent
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "accelerate", "einops", "huggingface_hub"])
    import torch
    gpus = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]; print(gpus, "torch", torch.__version__, flush=True)
    assert len(gpus) >= 2, "choose the accelerator GPU T4 x2"
    global WEIGHTS
    stored = [p.parent for p in Path("/kaggle/input").rglob("config.json") if "patram15" in p.read_text(errors="ignore")]
    if stored: WEIGHTS = str(stored[0]); print("using the stored model", WEIGHTS, flush=True)     # from the shuddhi-weights notebook: no token needed
    else:
        from huggingface_hub import snapshot_download
        from kaggle_secrets import UserSecretsClient
        snapshot_download(REPO, revision=manifest["settings"][0]["revision"], local_dir=WEIGHTS, token=UserSecretsClient().get_secret("HF_TOKEN"))
    state = {}; load = make_loader(state)
    if manifest.get("control"):                                   # the model's own sample page, with a published answer
        ask = load(manifest["settings"][0])
        a = ask(Path(WEIGHTS, "examples/assets/electricity-bill.png").read_bytes(), "Extract the consumer name, consumer number, tariff category and amount payable as JSON.", 512)
        print("CONTROL:", a["text"], "\nEXPECTED: Mr. A. Kumar, 1345271587, DOMESTIC (LT), Rs.4842", flush=True)
        Path("/kaggle/working/control.json").write_text(json.dumps(a), encoding="utf-8"); del ask
    info = run_jobs(manifest, folder, OUT, load)
    Path("/kaggle/working/run_info.json").write_text(json.dumps(dict(gpus=gpus, torch=torch.__version__, python=sys.version, problems=info), indent=1))
    print("finished", len(list(OUT.glob("*.json"))), "answers;", len(info), "problems")


if __name__ == "__main__" and os.path.exists("/kaggle/input"):
    main()
