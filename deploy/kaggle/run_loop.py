# ---- One session that reads whole pages and looks again at the doubtful numbers straight away.
# In: manifest.json, images.bin (pages), code.bin (our src/, bench/ and cpp/). It gets the POSITION of each number, never its value.
# Out: every answer in answers/, in the usual format. Development answers are also printed, so they can be used before the run ends.
import faulthandler, hashlib, shutil, traceback


class SessionReader:
    """Same face as shuddhi.patram.Patram: read(image, prompt). Saves each answer once."""
    def __init__(self, ask, settings, out, answer_key, show=False): self.ask, self.settings, self.out, self.key, self.show, self.n = ask, settings, out, answer_key, show, 0
    def read(self, image, prompt):
        sha = hashlib.sha256(image).hexdigest(); key = self.key(sha, prompt, self.settings); path = self.out / f"{key}.json"
        if path.exists(): return json.loads(path.read_text(encoding="utf-8"))
        a = self.ask(image, prompt, self.settings["max_tokens"]); a.update(key=key, image_sha256=sha, prompt=prompt, settings=self.settings); self.n += 1
        tmp = self.out / "part"; tmp.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8"); tmp.replace(path)
        if self.show: print("ANS " + json.dumps({k: v for k, v in a.items() if k != "logprobs"}), flush=True)
        return a


def session(m, images, out, ask, clock=time.time):
    """m: the manifest. images: name -> bytes. Works through the pages in order and stops cleanly when time is up."""
    from bench.synthetic_looks import Looker
    try: from bench.bill_looks import BillLooker
    except ImportError: BillLooker = None
    from shuddhi import looks, pipeline
    try: from shuddhi.second_look import SecondLook
    except ImportError: SecondLook = None
    from shuddhi.patram import answer_key
    out.mkdir(parents=True, exist_ok=True); start, problems, places = clock(), [], {}; left = lambda: m["stop_after"] - (clock() - start)
    for n, p in enumerate(m["pages"]):
        if left() < 0: problems.append(f"time is up before page {n}"); break
        try:
            show = p["set"] in m.get("show", ["dev"]); whole = SessionReader(ask, m["page_settings"], out, answer_key, show); near = SessionReader(ask, m["crop_settings"], out, answer_key, show); t0 = clock()
            image = images(p["image"]); text = whole.read(image, m["prompt"])["text"]; index = {}; look = BillLooker(p["layout"], image, text, near, index) if "layout" in p else SecondLook(image, text, near, index) if p.get("find") else Looker(p["boxes"], image, text, near); blind = set()
            def again(kind, row, col, count):
                if kind in looks.BLIND:
                    if (row, col) not in blind and len(blind) >= m["blind_limit"]: return None
                    blind.add((row, col))
                return look(kind, row, col, count)
            pipeline.run(text, m["models"], m["settings"], again)
            if p.get("find"): print("FOUND " + json.dumps(dict(page=p["image"][:8], why=look.why)), flush=True)
            if "layout" in p or p.get("find"): places[p["image"].split(".")[0]] = index; (out.parent / "bill_crops.json").write_text(json.dumps(places)); print("IDX " + json.dumps({p["image"].split(".")[0]: index}), flush=True)
            for i in range(len(p.get("boxes", []))): near.read(*look.crop(looks.ROW, i, 0))              # every row and column, for the voting baselines
            for j in range(len(p["boxes"][0]) if "boxes" in p else 0): near.read(*look.crop(looks.COLUMN, 0, j))
            print(f"page {n} {p['set']} {p['image'][:8]}: {near.n} extra looks, {len(blind)} numbers seen alone, {clock() - t0:.0f} s, {left():.0f} s left", flush=True)
        except Exception as e: problems.append(f"page {n}: {type(e).__name__}: {e}"[:300]); print(problems[-1]); traceback.print_exc()
    for p in m["pages"]:                                          # baseline: Patram told to abstain
        if left() < 0: problems.append("time is up in the abstain baseline"); break
        if p["set"] in m["abstain_sets"]: SessionReader(ask, m["page_settings"], out, answer_key).read(images(p["image"]), m["abstain_prompt"])
    return problems


def receipts(m, out, ask, count):
    """Public benchmark: the first `count` test receipts of CORD (CC BY 4.0), fetched by this session from Hugging Face."""
    import pandas as pd
    from huggingface_hub import HfApi, hf_hub_download
    from shuddhi.patram import answer_key
    repo = "naver-clova-ix/cord-v2"; name = sorted(f for f in HfApi().list_repo_files(repo, repo_type="dataset") if "test" in f and f.endswith(".parquet"))[0]
    d = pd.read_parquet(hf_hub_download(repo, name, repo_type="dataset")).head(count); r = SessionReader(ask, m["page_settings"], out, answer_key); folder = Path("/kaggle/working/cord"); folder.mkdir(exist_ok=True); truth = []
    for i, x in enumerate(d.itertuples()): image = x.image["bytes"]; (folder / f"{i:03d}.png").write_bytes(image); r.read(image, m["prompt"]); truth.append(dict(file=f"{i:03d}.png", truth=json.loads(x.ground_truth))); (folder / "truth.json").write_text(json.dumps(truth))


def loop_main():
    global WEIGHTS
    folder = next(Path("/kaggle/input").rglob("manifest.json")).parent; m = json.loads((folder / "manifest.json").read_text(encoding="utf-8")); code = Path("/tmp/code"); start = time.time()
    zipfile.ZipFile(folder / "code.bin").extractall(code); (code / "out").mkdir(exist_ok=True); sys.path[:0] = [str(code / "src"), str(code)]
    subprocess.check_call(["g++", "-O3", "-std=c++17", str(code / "cpp/decoder.cpp"), "-o", str(code / "out/decoder")]); print("decoder built", flush=True)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.6", "accelerate", "einops"])
    import torch
    print([torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())], "torch", torch.__version__, flush=True); assert torch.cuda.device_count() >= 2
    stored = next(p.parent for p in Path("/kaggle/input").rglob("config.json") if "patram15" in p.read_text(errors="ignore")); WEIGHTS = "/tmp/patram"; t = time.time()
    for f in sorted(stored.iterdir()):                            # loading straight from Kaggle's shared storage hung on 28 December
        if f.is_file(): shutil.copyfile(f, Path(WEIGHTS, f.name)) if Path(WEIGHTS).exists() else (Path(WEIGHTS).mkdir(), shutil.copyfile(f, Path(WEIGHTS, f.name)))
    print(f"model copied to this machine in {time.time() - t:.0f} s", flush=True); faulthandler.dump_traceback_later(240, repeat=False, file=sys.__stderr__)
    ask = make_loader({})(m["page_settings"]); faulthandler.cancel_dump_traceback_later(); print("model loaded", flush=True); pages = zipfile.ZipFile(folder / "images.bin"); problems = session(m, pages.read, OUT, ask)
    try: m["receipts"] and receipts(m, OUT, ask, m["receipts"])
    except Exception as e: problems.append(f"receipts: {type(e).__name__}: {e}"[:300]); traceback.print_exc()
    Path("/kaggle/working/run_info.json").write_text(json.dumps(dict(torch=torch.__version__, problems=problems, seconds=round(time.time() - start)), indent=1)); print("finished", len(list(OUT.glob("*.json"))), "answers;", problems)


if os.path.exists("/kaggle/input"): loop_main()
