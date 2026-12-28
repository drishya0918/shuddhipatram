"""`make eval-live` really asks the server for pages and crops, and never touches our saved results. Uses a pretend server."""
import hashlib, json, random
from pathlib import Path
import pytest
from bench import evaluate as ev
from bench.make_pages import make_page
from shuddhi.decoder import BINARY
from tests.mock_patram import html, serve


@pytest.mark.skipif(not BINARY.exists() or not ev.FROZEN.exists(), reason="needs the decoder and frozen settings")
def test_live(tmp_path):
    class Answers(dict):
        def get(self, k, d=None): return super().get(k, "nothing clear")
    jpg, t = make_page(random.Random(3), "dev", .6); t["file"] = "0.jpg"; (tmp_path / "0.jpg").write_bytes(jpg); (tmp_path / "truth.json").write_text(json.dumps([t])); before = Path("results/results.json").read_bytes()
    srv, url = serve(Answers({hashlib.sha256(jpg).hexdigest(): html(t, {})})); r = ev.test(folder=tmp_path, cache=tmp_path / "cache", out=tmp_path / "live.json", proofs=None, url=url)
    assert srv.calls > 5 and r["pages_read"] == 1 and url in r["precision"] and r["methods"][ev.ONCE]["right"] == 1 and Path("results/results.json").read_bytes() == before
