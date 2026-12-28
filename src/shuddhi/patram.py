"""The only place that talks to Patram.
In: image bytes + prompt. Out: a dict with the text, token log-probabilities (or None) and timing.
Every answer is saved on disk, keyed by image hash + prompt + settings, so results can be re-run without a GPU."""
import base64, hashlib, json, math, os, tempfile, time
from pathlib import Path
import requests

REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"  # Hugging Face commit of bharatgenai/Patram1.5-7B


class CacheMiss(RuntimeError):
    pass


def answer_key(image_sha256: str, prompt: str, settings: dict) -> str:
    """The name an answer is saved under. Any change of image, prompt or setting gives a new name."""
    return hashlib.sha256(json.dumps([image_sha256, prompt, settings], sort_keys=True).encode()).hexdigest()


class Patram:
    def __init__(self, url=None, cache="cache/patram", model="patram", revision=REVISION,
                 max_tokens=8192, offline=False, timeout=600, retries=3, post=None, settings=None):
        self.url = (url or os.environ.get("PATRAM_URL", "http://localhost:8000")).rstrip("/")
        self.cache, self.offline, self.timeout, self.retries = Path(cache), offline, timeout, retries
        self.post = post or self._http      # `post` lets Modal carry the request without a public web address
        # `settings` names another way of running Patram (see configs/reader.json), so its answers never mix with these
        self.settings = settings or dict(model=model, revision=revision, max_tokens=max_tokens,
                             temperature=0, seed=0, logprobs=True, top_logprobs=5)

    def key(self, image: bytes, prompt: str) -> str:
        return answer_key(hashlib.sha256(image).hexdigest(), prompt, self.settings)

    def read(self, image: bytes, prompt: str, known_as: str | None = None) -> dict:
        """`known_as`: the crop's hash on the machine that asked Patram (cache/crops.json). Only used to find a saved answer."""
        key = answer_key(known_as, prompt, self.settings) if known_as and self.offline else self.key(image, prompt)
        path = self.cache / key[:2] / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        if self.offline:
            raise CacheMiss(key)
        answer = self._call(image, prompt)
        answer.update(key=key, image_sha256=hashlib.sha256(image).hexdigest(), prompt=prompt, settings=self.settings)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")  # write then rename: no half-written answers
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(answer, f, ensure_ascii=False)
        os.replace(tmp, path)
        return answer

    def _http(self, body):
        token = os.environ.get("PATRAM_API_KEY")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        r = requests.post(f"{self.url}/v1/chat/completions", json=body, headers=headers, timeout=self.timeout)
        return r.status_code, r.text

    def _call(self, image, prompt):
        mime = "image/png" if image[:4] == b"\x89PNG" else "image/jpeg"
        uri = f"data:{mime};base64,{base64.b64encode(image).decode()}"
        body = {k: v for k, v in self.settings.items() if k != "revision"}
        body["messages"] = [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": uri}}, {"type": "text", "text": prompt}]}]
        note, tries = None, 0
        while True:
            start = time.time()
            try:
                status, text = self.post(body)
            except (requests.ConnectionError, requests.Timeout):
                status, text = 503, "no connection"
            if status == 400 and "logprob" in text.lower() and "logprobs" in body:
                note = "server refused logprobs"
                body.pop("logprobs"); body.pop("top_logprobs")
                continue
            if status >= 500 and tries + 1 < self.retries:
                tries += 1
                time.sleep(2 ** tries)
                continue
            if status != 200:
                raise RuntimeError(f"Patram server said {status}: {text[:300]}")
            break
        data = json.loads(text)
        choice = data["choices"][0]
        lp = (choice.get("logprobs") or {}).get("content")
        clean = lambda x: x if x is not None and math.isfinite(x) else None
        return dict(text=choice["message"]["content"] or "", finish_reason=choice.get("finish_reason"),
                    logprobs=[[t["token"], clean(t["logprob"])] for t in lp] if lp else None,
                    logprobs_note=note, seconds=round(time.time() - start, 3), served_model=data.get("model"),
                    usage=data.get("usage"))
