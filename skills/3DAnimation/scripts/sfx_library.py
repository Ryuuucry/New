#!/usr/bin/env python3
"""sfx_library.py - real recorded SFX, CC0 only. No key, no plugins.
  sfx_library.py fetch   download the clips in IDS, refuse anything not CC0, write 48 kHz WAV + assets/sfx/catalog.json
  sfx_library.py list    print the catalog with the detected hit times
Source: FSD50K (Freesound clips), huggingface.co/datasets/Fhrozen/FSD50k. Licence = the data set's own per-clip list."""
import concurrent.futures as cf, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np, requests
ROOT = Path(__file__).resolve().parent.parent; SFX = ROOT / "assets/sfx"; CAT = SFX / "catalog.json"
BASE = "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/"; SR = 48000
IDS = dict(ratchet="386203", cards="412550", stone="174788 381156 174798 363114", debris="321143 132929 367622", boom="401609 390155",
           thud="332668 400997", rumble="156323 431390", fire="386379 386380 387924 395883", whoosh="402262 394099 394103 402657 392404",
           cloth="396429 381656", step="422756 422762", metal="386113 386117 431156 392070", thunder="424136 394071", electric="396240 22033",
           riser="153401 428611 373939", drum="373914 375530", glass="389804", crack="395423 400653", choir="394226 274121", strings="372862")


def load(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).astype(float)


def hits(x, n=8):
    """start time (s) and strength (dB under the loudest) of the clearest attacks"""
    w = SR // 100; e = np.array([np.sqrt(np.mean(x[i:i + w] ** 2)) for i in range(0, len(x) - w, w)]) + 1e-6; d = 20 * np.log10(e / e.max()); out = []
    for i in range(len(d)):
        if d[i] > -24 and d[i] - d[max(0, i - 6):i].min(initial=-60 if i < 2 else 0) > 9 and (not out or i * .01 - out[-1][0] > .12): out.append((round(i * .01, 2), round(float(d[i:i + 5].max()), 1)))
    return sorted(sorted(out, key=lambda h: -h[1])[:n])


def fetch():
    SFX.joinpath("fsd50k").mkdir(parents=True, exist_ok=True); meta = {}
    for s in ("dev", "eval"):
        for k, v in requests.get(BASE + f"metadata/{s}_clips_info_FSD50K.json", timeout=60).json().items(): meta[k] = (s, v)
    def one(a):
        role, i = a; s, m = meta[i]; lic = m["license"]
        if "publicdomain/zero" not in lic: return print("REFUSED, not CC0:", i, lic)
        r = requests.get(BASE + f"clips/{s}/{i}.wav", timeout=60); r.raise_for_status(); src = SFX / "fsd50k" / f"{role}_{i}.src"; out = src.with_suffix(".wav"); src.write_bytes(r.content)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", "highpass=f=28", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(out)], check=True); src.unlink(); x = load(out)
        return dict(id=i, role=role, file=str(out.relative_to(ROOT)), title=m["title"], uploader=m["uploader"], license=lic, source=f"https://freesound.org/s/{i}/", sha256=hashlib.sha256(out.read_bytes()).hexdigest(), seconds=round(len(x) / SR, 2), peak_db=round(float(20 * np.log10(abs(x).max() + 1e-9)), 1), hits=hits(x))
    with cf.ThreadPoolExecutor(8) as ex: rows = [r for r in ex.map(one, [(r, i) for r, v in IDS.items() for i in v.split()]) if r]
    CAT.write_text(json.dumps(dict(source="FSD50K", clips=rows), indent=1)); show()


def show():
    for r in json.loads(CAT.read_text())["clips"]: print(r["role"], r["id"], r["title"][:38], f"{r['seconds']}s pk{r['peak_db']}", " ".join(f"{a}({b:.0f})" for a, b in r["hits"]))


if __name__ == "__main__": {"fetch": fetch, "list": show}[sys.argv[1]]()
