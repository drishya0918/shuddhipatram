"""Makes the submission video from the real slides, the real demo and a real run of the proof checker. Every number spoken comes from the results.
Out: out/upload/video.mp4 and video.srt. Needs Windows (voice), Chrome or Edge, ffmpeg.
Usage: python scripts/make_video.py                 voice already on this PC
       python scripts/make_video.py text            writes out/upload/voice_text.txt, to paste into a voice website
       python scripts/make_video.py voice.mp3       uses the recording made from that text; it is cut at the long pauses
       python scripts/make_video.py 4:a.mp3 3:b.mp3 several recordings, each with how many lines it holds. Better: long recordings fade"""
import functools, http.server, json, re, subprocess, sys, textwrap, threading, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.sax.saxutils import escape
sys.path[:0] = [".", "src", "scripts"]
from PIL import Image, ImageDraw, ImageFont
import fill_submission, make_pdfs
W = Path("out/video").resolve(); W.mkdir(parents=True, exist_ok=True); FONT = lambda n, bold=False: ImageFont.truetype(f"C:/Windows/Fonts/{'segoeuib' if bold else 'segoeui'}.ttf", n); num = lambda n: f"{n:,}"


def script():
    v = fill_submission.values(); r = json.loads(Path("results/results.json").read_text()); us = r["methods"]["Shuddhipatram"]; pages = json.loads(Path("app/data/pages.json").read_text(encoding="utf-8")); pc = lambda s: s.replace("%", " percent")
    k = next(i for i, s in enumerate(pages[0]["slips"]) if s["open"] == "paper"); red = [re.sub(r"\D", "", x["text"] or "") for x in pages[0]["cells"][k]["reads"]]; printed, needs = pages[0]["printed"][k], pages[0]["expected"][k]; assert len(red) == 5 and set(red) == {str(printed)}
    j = next(i for i, s in enumerate(pages[1]["slips"]) if s["open"] == "repaired"); reads = [re.sub(r"\D", "", x["text"] or "") for x in pages[1]["cells"][j]["reads"]]; fixed = pages[1]["printed"][j]; assert reads[0] != str(fixed) and str(fixed) in reads[1:] and len(pages[1]["slips"][j]["equations"]) == 2
    assert pages[3]["title"] == "Where we fail" and "stayed under" in v["limit_sentence"] and "all 4 other" in v["limit_sentence"] and "better than our margin" in v["equal_sentence"]
    return [("s1", "This is Shuddhipatram. Patram 1.5 reads a scanned table, and we work out which numbers you can trust."),
        ("s2", "When a total does not match, there are two very different reasons. The software misread a number. Or the paper itself is wrong."),
        ("s2", f"Tools that only make totals agree mix these up. On our test pages, the usual repair quietly hid {v['hidden_by_rival']} of {v['planted']} mistakes that were printed on the paper."),
        ("s3", "A table checks itself. In this small example, the row and the column both need 410, but the page says 420."), ("s3", "If Patram sees 420 every time it looks, the paper is wrong, not the reading."),
        ("d1", "Here is a page from our test. The green numbers are accepted. One number is red."), ("d1n", f"Patram read it five times, twice with nothing else in view. Every time, it saw {num(printed)}. The sums need {num(needs)}."),
        ("d1", "So we do not change it. We list it on an errata sheet: what is printed, and what would add up."), ("d2n", f"On this page the reading was wrong. Patram first read {num(int(reads[0]))}. Other looks saw {num(fixed)}, and both sums agree. So the number is repaired."),
        ("d4", "This page is hard, and it includes mistakes that we did not catch."), ("d4s", "If you want to be safer, raise the bar. Fewer numbers are accepted, and more go to a person."),
        ("s6", f"On {v['s1_pages']} new pages, we accepted {pc(v['accepted_pct'])} of the numbers, and {pc(v['wrong_pct'])} of those were wrong. Patram alone was wrong on {pc(v['once_wrong_pct'])}."),
        ("s6", "We aimed for less than 1 percent wrong. We stayed under that, and the other methods with a cutoff did not. The price is that we accept fewer numbers."),
        ("term", "Every decision has a proof file. A separate small program checks them all, without our other code."), ("s9", f"It has limits. We missed {us['paper_missed']} of the {v['planted']} paper mistakes. And at an equal share accepted, Patram's own confidence makes fewer errors than we do."),
        ("s9", "Our test pages are drawn by us, and second looks do not work on real scans yet."), ("s10", "Next, we want to combine our sums with Patram's confidence. The code, the proofs and the demo are in the repository. Thank you.")]


def pictures():
    S = make_pdfs.S; deck = W / "deck.png"
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory="app")); threading.Thread(target=web.serve_forever, daemon=True).start(); at = f"http://127.0.0.1:{web.server_port}/"
    shots = {"d1": "?page=1", "d1n": "?page=1&number=paper", "d2n": "?page=2&number=repaired", "d4": "?page=4", "d4s": "?page=4&sure=6"}
    jobs = [("--window-size=1280,7200", "--force-device-scale-factor=1.25", f"--screenshot={deck}", (S / "deck.html").as_uri())] + [("--window-size=1400,1000", "--force-device-scale-factor=2", f"--screenshot={W / (n + '_raw.png')}", at + q) for n, q in shots.items()]
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda j: make_pdfs.chrome("--hide-scrollbars", *j), jobs))
    out = {}; d = Image.open(deck).convert("RGB"); assert d.size == (1600, 9000), d.size
    for i in range(10): out[f"s{i + 1}"] = d.crop((0, 900 * i, 1600, 900 * i + 900))
    for n in shots: out[n] = Image.open(W / f"{n}_raw.png").convert("RGB").crop((0, 370, 2800, 1945)).resize((1600, 900), Image.LANCZOS)
    files = sorted(str(p.as_posix()) for p in Path("results/proofs").glob("*.json")); done = subprocess.run([sys.executable, "verify/check_proof.py", *files, "--cache", "cache/patram"], capture_output=True, text=True, encoding="utf-8"); assert done.returncode == 0, done.stdout[-300:]
    t = Image.new("RGB", (1600, 900), "#14181f"); g = ImageDraw.Draw(t); lines = done.stdout.strip().splitlines(); mono = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 32); g.text((60, 50), "> python verify/check_proof.py results/proofs/*.json --cache cache/patram", font=mono, fill="#8fb7ea")
    for i, l in enumerate(lines[-15:]): g.text((60, 120 + 47 * i), l, font=mono, fill="#ffffff" if i == 14 else "#aab2bd")
    out["term"] = t; return out


def frame(pic, text, path):
    f = Image.new("RGB", (1920, 1080), "#fbfaf7"); f.paste(pic, (160, 0)); g = ImageDraw.Draw(f); g.rectangle((0, 916, 1920, 1080), fill="#1d2430"); font = FONT(38); rows = textwrap.wrap(text, 92); assert len(rows) <= 3, text; font = font if len(rows) < 3 else FONT(34); step = 50 if len(rows) < 3 else 44
    for i, r in enumerate(rows): g.text((960, 998 + (i - (len(rows) - 1) / 2) * step), r, font=font, fill="white", anchor="mm")
    f.save(path)


def text():
    """The narration for a voice website: one line per scene, with a long pause between lines so the recording can be cut again."""
    out = Path("out/upload/voice_text.txt"); out.parent.mkdir(parents=True, exist_ok=True); t = '\n<break time="1.8s" />\n'.join(t.replace("Shuddhipatram", "Shuddhi Patram") for _, t in script()); out.write_text(t, encoding="utf-8"); print(out, len(t), "characters")


def cut(recording, files):
    """Cuts one recording into one file per line, at the longest pauses. Fails if those pauses do not stand out from the ordinary ones."""
    whole = W / "voice.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", recording, "-ar", "48000", "-ac", "1", whole], check=True)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", whole, "-af", "loudnorm=I=-16,silencedetect=n=-38dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    with wave.open(str(whole)) as w: end = w.getnframes() / w.getframerate()
    a, b = ([float(x) for x in re.findall(rf"silence_{k}: (-?[\d.]+)", log)] for k in ("start", "end")); gaps = sorted(((y - x, max(0, x), y) for x, y in zip(a, b) if x > .3 and y < end - .3), reverse=True); need = len(files) - 1
    assert len(gaps) >= need, f"found {len(gaps)} pauses, need {need}"; spare = gaps[need][0] if len(gaps) > need else 0; print(f"shortest pause between lines {gaps[need - 1][0]:.2f} s, longest pause inside a line {spare:.2f} s"); assert gaps[need - 1][0] > spare + .25, "cannot tell the pauses between lines from the others"
    marks = sorted(gaps[:need], key=lambda g: g[1]); starts = [max(0, (b[0] if a and a[0] < .3 else 0) - .08)] + [g[2] - .08 for g in marks]; ends = [g[1] + .12 for g in marks] + [a[-1] + .12 if len(a) and (len(b) < len(a) or b[-1] >= end - .3) else end]
    speed = max(1., (sum(y - x for x, y in zip(starts, ends)) + 12) / 172); assert speed <= 1.15, f"the voice is too slow for 3 minutes ({speed:.2f}x)"
    for f, x, y in zip(files, starts, ends): subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{x:.3f}", "-to", f"{y:.3f}", "-i", whole, "-af", f"atempo={speed:.4f}", "-c:a", "pcm_s16le", f], check=True)


def level(f):
    """Brings one line to the same speech loudness as the others."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr; now = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]); t = f + ".tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-af", f"volume={-17 - now:.2f}dB,alimiter=limit=0.84:level=false", "-c:a", "pcm_s16le", t], check=True); Path(t).replace(f); return now


def main(*recordings):
    S = script(); pics = pictures(); say = lambda t: re.sub("Patram", '<phoneme alphabet="ipa" ph="ˈpʌtrəm">Patram</phoneme>', re.sub("Shuddhipatram", "@@", escape(t))).replace("@@", '<phoneme alphabet="ipa" ph="ʃʊdiˈpʌtrəm">Shuddhipatram</phoneme>')
    L = [dict(file=str(W / f"{i:02d}.wav"), ssml=f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><prosody rate="0.97">{say(t)}</prosody></speak>') for i, (_, t) in enumerate(S)]; (W / "lines.json").write_text(json.dumps(L), encoding="utf-8")
    if recordings:
        parts = [r.split(":", 1) if re.match(r"\d+:", r) else (len(L), r) for r in recordings]; at = 0; assert sum(int(n) for n, _ in parts) == len(L)
        for n, r in parts: cut(r, [x["file"] for x in L[at:at + int(n)]]); at += int(n)
    else: subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts/speak.ps1", "-Lines", str(W / "lines.json")], check=True)
    loud = [level(x["file"]) for x in L]; print("loudness of the lines before levelling", [round(x) for x in loud]); assert max(loud) - min(loud) < 10, "the recording fades: record it in shorter pieces"
    clock, srt = 0., []; stamp = lambda s: f"{int(s // 3600):02d}:{int(s // 60) % 60:02d}:{int(s) % 60:02d},{int(s * 1000) % 1000:03d}"
    long = []
    for i, (p, t) in enumerate(S):
        with wave.open(L[i]["file"]) as w: n = w.getnframes() / w.getframerate()
        last = i + 1 == len(S); end = round((n + (1.6 if last else .75 if S[i + 1][0] != p else .4)) * 30) / 30; long.append(end); frame(pics[p], t, W / f"{i:02d}.png"); srt.append(f"{i + 1}\n{stamp(clock)} --> {stamp(clock + end - .1)}\n{t}\n"); clock += end
    def part(i): subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", W / f"{i:02d}.png", "-i", L[i]["file"], "-af", "adelay=150:all=1,apad", "-t", f"{long[i]:.4f}", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", W / f"{i:02d}.mkv"], check=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(part, range(len(S))))
    (W / "list.txt").write_text("".join(f"file '{i:02d}.mkv'\n" for i in range(len(S)))); out = Path("out/upload/video.mp4"); out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", W / "list.txt", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    Path("out/upload/video.srt").write_text("\n".join(srt), encoding="utf-8"); print(f"{out}: {clock:.0f} s, {out.stat().st_size / 1e6:.1f} MB"); assert clock < 178, "over 3 minutes"


if __name__ == "__main__": text() if sys.argv[1:] == ["text"] else main(*sys.argv[1:])
