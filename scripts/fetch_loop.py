"""Downloads everything a finished read-and-look-again job wrote. In: job name, owner, version. Out: checked answers in cache/patram,
receipt images and labels in data/real/cord (not committed), run_info.json. Safe to run again: it skips files already here.
Usage: python scripts/fetch_loop.py s1 OWNER 3"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
sys.path[:0] = ["scripts"]
import kaggle_job
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest


def listing(owner, slug, version):
    api = KaggleApi(); api.authenticate(); token = None; files = []
    while True:
        r = ApiListKernelSessionOutputRequest(); r.user_name, r.kernel_slug, r.version_label = owner, slug, api._kernel_version_label(version); api._set_paging(r, 200, token)
        with api.build_kaggle_client() as k: a = k.kernels.kernels_api_client.list_kernel_session_output(r)
        files += [(f.file_name, f.url) for f in a.files or []]; token = a.next_page_token
        if not token: return files


def main(name, owner, version, wanted=("answers/", "cord/", "run_info.json")):
    out = (Path("out/kaggle") / name / "result").resolve(); files = [f for f in listing(owner, f"shuddhi-{name}", version) if f[0].startswith(wanted)]; print(len(files), "files on Kaggle", flush=True)
    def get(f):
        to = (out / f[0]).resolve(); assert to.is_relative_to(out), f[0]
        if to.exists(): return 0
        r = requests.get(f[1], timeout=120); r.raise_for_status(); to.parent.mkdir(parents=True, exist_ok=True); part = to.with_name(to.name + ".part"); part.write_bytes(r.content); os.replace(part, to); return 1
    def careful(f):
        for _ in range(3):
            try: return get(f)
            except requests.RequestException as e: last = e
        print("failed", f[0], type(last).__name__); return 0
    with ThreadPoolExecutor(12) as ex: print(sum(ex.map(careful, files)), "downloaded")
    missing = [f for f, _ in files if not (out / f).exists()]; print(kaggle_job.fetch(out), "answers in the cache;", len(missing), "still missing"); return not missing


if __name__ == "__main__": sys.exit(not main(sys.argv[1], sys.argv[2], sys.argv[3]))
