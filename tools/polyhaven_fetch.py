#!/usr/bin/env python3
"""
Poly Haven CC0 Asset Fetcher Helper (Powered by Poly Haven - https://polyhaven.com).
Stdlib-only so it runs inside both Colab Python and headless Blender's bundled Python.

CLI usage:
    python3 ~/tools/polyhaven_fetch.py search "brick wall" --type textures --limit 8
    python3 ~/tools/polyhaven_fetch.py files studio_small_09
    python3 ~/tools/polyhaven_fetch.py get studio_small_09 --res 2k --fmt exr
    python3 ~/tools/polyhaven_fetch.py get red_brick --res 2k --fmt blend
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API_BASE = "https://api.polyhaven.com"
USER_AGENT = os.environ.get(
    "POLYHAVEN_USER_AGENT",
    "polyhaven-fetch/4.0 (headless Blender asset fetcher)",
)
ALLOWED_HOSTS = ("api.polyhaven.com", "dl.polyhaven.org", "cdn.polyhaven.org")
ASSET_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
RES_ORDER = ("1k", "2k", "4k", "8k", "16k")
TYPE_INT_MAP = {0: "hdri", 1: "texture", 2: "model"}
PBR_MAP_KEYS = ("Diffuse", "diff", "col", "Rough", "rough", "nor_gl", "nor_dx", "arm", "ao", "Displacement", "disp", "Metal", "spec")
MAX_FILE_BYTES = 256 * 1024 * 1024  # 256 MiB per file safety cap

_CATALOG_CACHE = {}
_CACHE_TTL_SEC = 600


def default_cache_dir():
    env_dir = os.environ.get("POLYHAVEN_CACHE_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    return Path("/tmp/polyhaven_cache")


def _check_url(url):
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https":
        raise ValueError(f"Refused non-HTTPS URL: {url}")
    if host in ALLOWED_HOSTS or host.endswith(".polyhaven.org") or host.endswith(".polyhaven.com"):
        return url
    raise ValueError(f"Refused host outside Poly Haven: {host}")


def _http_get_json(url, timeout=30):
    _check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(16 * 1024 * 1024)
    return json.loads(raw.decode("utf-8"))


def _safe_rel_path(rel_str):
    rel_str = str(rel_str or "").strip()
    if not rel_str or rel_str.startswith("/") or "\\" in rel_str or ":" in rel_str:
        raise ValueError(f"Unsafe relative path from API: {rel_str!r}")
    parts = Path(rel_str).parts
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"Unsafe relative path traversal: {rel_str!r}")
    return Path(*parts)


def _file_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _download_one(url, dst_path, expected_md5="", overwrite=False):
    _check_url(url)
    dst_path = Path(dst_path)
    if dst_path.is_symlink():
        raise ValueError(f"Refusing to overwrite symlink: {dst_path}")
    if dst_path.exists() and not overwrite:
        if not expected_md5 or _file_md5(dst_path) == expected_md5.lower():
            return "cached", dst_path.stat().st_size

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dst_path.with_name(dst_path.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    total = 0
    h = hashlib.md5()
    try:
        with urllib.request.urlopen(req, timeout=90) as resp, open(part_path, "wb") as out_fh:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_FILE_BYTES:
                    raise ValueError(f"File exceeds 256 MiB safety cap: {url}")
                out_fh.write(chunk)
                h.update(chunk)
        if expected_md5 and h.hexdigest().lower() != expected_md5.lower():
            raise ValueError(f"MD5 mismatch for {dst_path.name}: expected {expected_md5}, got {h.hexdigest()}")
        part_path.replace(dst_path)
        return "downloaded", total
    except Exception:
        part_path.unlink(missing_ok=True)
        raise


def _pick_res(available_keys, wanted="2k"):
    wanted = str(wanted or "2k").lower().strip()
    if wanted in available_keys:
        return wanted
    res_keys = [k for k in available_keys if re.fullmatch(r"\d+k", k.lower())]
    if not res_keys:
        return next(iter(available_keys))
    def _num(k):
        return int(k[:-1])
    target_n = int(wanted[:-1]) if re.fullmatch(r"\d+k", wanted) else 2
    return sorted(res_keys, key=lambda k: (abs(_num(k) - target_n), _num(k)))[0]


def search_assets(query="", asset_type="all", category="", limit=10):
    atype = str(asset_type or "all").lower().strip()
    if atype not in ("all", "hdris", "textures", "models"):
        raise ValueError("asset_type must be one of: all, hdris, textures, models")
    cat = str(category or "").strip()
    cache_key = (atype, cat.lower())
    now = time.time()
    cached = _CATALOG_CACHE.get(cache_key)
    if cached and now - cached[0] < _CACHE_TTL_SEC:
        catalog = cached[1]
    else:
        qs = []
        if atype != "all":
            qs.append(f"t={urllib.parse.quote(atype)}")
        if cat:
            qs.append(f"c={urllib.parse.quote(cat)}")
        url = f"{API_BASE}/assets" + ("?" + "&".join(qs) if qs else "")
        catalog = _http_get_json(url)
        _CATALOG_CACHE[cache_key] = (now, catalog)

    tokens = [t for t in re.split(r"[\s,/_-]+", str(query or "").lower().strip()) if t]
    scored = []
    for aid, meta in catalog.items():
        if not isinstance(meta, dict):
            continue
        name = str(meta.get("name") or aid)
        cats = [str(c).lower() for c in (meta.get("categories") or [])]
        tags = [str(t).lower() for t in (meta.get("tags") or [])]
        haystack = " ".join([aid.lower(), name.lower(), *cats, *tags])
        if tokens:
            hits = sum(1 for tok in tokens if tok in haystack)
            if hits == 0:
                continue
            exact_bonus = 3 if all(tok in haystack for tok in tokens) else 0
            id_bonus = 2 if any(tok in aid.lower() for tok in tokens) else 0
            score = hits + exact_bonus + id_bonus
        else:
            score = 1
        dl = int(meta.get("download_count") or 0)
        t_label = TYPE_INT_MAP.get(meta.get("type"), atype.rstrip("s") if atype != "all" else "asset")
        scored.append((score, dl, aid, t_label, name, tags[:5]))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    lim = max(1, min(int(limit or 10), 30))
    results = []
    for _, dl, aid, t_label, name, tags in scored[:lim]:
        results.append({
            "id": aid,
            "type": t_label,
            "name": name,
            "downloads": dl,
            "tags": tags,
        })
    return results


def list_asset_files(asset_id):
    aid = str(asset_id or "").strip()
    if not ASSET_ID_RE.match(aid):
        raise ValueError(f"Invalid Poly Haven asset_id: {aid!r}")
    data = _http_get_json(f"{API_BASE}/files/{aid}")
    summary = {}
    for top_key, val in data.items():
        if not isinstance(val, dict):
            continue
        res_map = {}
        for rk, rv in val.items():
            if isinstance(rv, dict) and re.fullmatch(r"\d+k", rk.lower()):
                res_map[rk] = sorted(rv.keys())
        if res_map:
            summary[top_key] = res_map
    return summary, data


def fetch_asset(asset_id, res="2k", fmt="auto", out_dir=None, overwrite=False):
    aid = str(asset_id or "").strip()
    if not ASSET_ID_RE.match(aid):
        raise ValueError(f"Invalid Poly Haven asset_id: {aid!r}")
    fmt = str(fmt or "auto").lower().strip()
    base_dir = Path(out_dir) if out_dir else (default_cache_dir() / aid)
    base_dir.mkdir(parents=True, exist_ok=True)

    summary, data = list_asset_files(aid)
    files_to_get = {}  # rel_path -> {url, md5}
    primary_rel = ""
    chosen_res = ""
    chosen_fmt = ""

    # Auto-select best format for Blender
    if fmt == "auto":
        if "hdri" in data:
            fmt = "exr"
        elif "blend" in data:
            fmt = "blend"
        elif "gltf" in data:
            fmt = "gltf"
        else:
            fmt = "pbr"

    if fmt in ("exr", "hdr"):
        hdri_block = data.get("hdri") or {}
        if not hdri_block:
            raise ValueError(f"Asset '{aid}' is not an HDRI. Available groups: {sorted(summary.keys())}")
        chosen_res = _pick_res(hdri_block.keys(), res)
        res_block = hdri_block[chosen_res]
        chosen_fmt = fmt if fmt in res_block else ("exr" if "exr" in res_block else next(iter(res_block.keys())))
        entry = res_block[chosen_fmt]
        primary_rel = f"{aid}_{chosen_res}.{chosen_fmt}"
        files_to_get[primary_rel] = entry

    elif fmt in ("blend", "gltf", "fbx", "usd"):
        grp = data.get(fmt) or {}
        if not grp:
            raise ValueError(f"Format '{fmt}' not available for '{aid}'. Available: {sorted(summary.keys())}")
        chosen_res = _pick_res(grp.keys(), res)
        res_block = grp[chosen_res]
        inner_key = fmt if fmt in res_block else next(iter(res_block.keys()))
        entry = res_block[inner_key]
        ext = "blend" if fmt == "blend" else inner_key
        primary_rel = f"{aid}_{chosen_res}.{ext}"
        chosen_fmt = fmt
        files_to_get[primary_rel] = entry
        for inc_rel, inc_entry in (entry.get("include") or {}).items():
            if isinstance(inc_entry, dict) and inc_entry.get("url"):
                files_to_get[inc_rel] = inc_entry

    elif fmt == "pbr":
        chosen_fmt = "pbr"
        for map_key in PBR_MAP_KEYS:
            mblock = data.get(map_key)
            if not isinstance(mblock, dict):
                continue
            r_pick = _pick_res(mblock.keys(), res)
            chosen_res = chosen_res or r_pick
            r_dict = mblock.get(r_pick) or {}
            ext_pick = "jpg" if "jpg" in r_dict else ("png" if "png" in r_dict else ("exr" if "exr" in r_dict else next(iter(r_dict.keys()), "")))
            if ext_pick and isinstance(r_dict.get(ext_pick), dict):
                rel = f"textures/{aid}_{map_key}_{r_pick}.{ext_pick}"
                files_to_get[rel] = r_dict[ext_pick]
                if not primary_rel:
                    primary_rel = rel
        if not files_to_get:
            raise ValueError(f"No PBR maps found for '{aid}'. Available: {sorted(summary.keys())}")
    else:
        raise ValueError(f"Unsupported fmt '{fmt}'. Use: auto, blend, exr, hdr, gltf, pbr")

    downloaded = []
    cached = []
    total_bytes = 0
    for rel_str, entry in files_to_get.items():
        safe_rel = _safe_rel_path(rel_str)
        dst = (base_dir / safe_rel).resolve()
        if not str(dst).startswith(str(base_dir.resolve())):
            raise ValueError(f"Path escaped output directory: {rel_str}")
        status, nbytes = _download_one(entry["url"], dst, expected_md5=entry.get("md5", ""), overwrite=overwrite)
        total_bytes += nbytes
        if status == "cached":
            cached.append(str(dst))
        else:
            downloaded.append(str(dst))

    primary_path = str((base_dir / _safe_rel_path(primary_rel)).resolve())
    return {
        "asset_id": aid,
        "resolution": chosen_res,
        "format": chosen_fmt,
        "dir": str(base_dir.resolve()),
        "primary_file": primary_path,
        "downloaded": len(downloaded),
        "cached": len(cached),
        "total_bytes": total_bytes,
        "files": downloaded + cached,
        "source": f"https://polyhaven.com/a/{aid}",
        "attribution": "Powered by Poly Haven (CC0)",
    }


def main():
    p = argparse.ArgumentParser(description="Poly Haven CC0 Asset Fetcher (Powered by Poly Haven)")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("search", help="Search Poly Haven assets")
    ps.add_argument("query", nargs="?", default="", help="Search keywords")
    ps.add_argument("--type", dest="asset_type", default="all", choices=["all", "hdris", "textures", "models"])
    ps.add_argument("--category", default="")
    ps.add_argument("--limit", type=int, default=10)
    ps.add_argument("--json", action="store_true")

    pf = sub.add_parser("files", help="List available formats/resolutions for an asset ID")
    pf.add_argument("asset_id")

    pg = sub.add_parser("get", help="Download a Poly Haven asset + included textures")
    pg.add_argument("asset_id")
    pg.add_argument("--res", default="2k", help="1k, 2k, 4k, 8k (default: 2k)")
    pg.add_argument("--fmt", default="auto", choices=["auto", "blend", "exr", "hdr", "gltf", "pbr"])
    pg.add_argument("--out", default="", help="Custom output directory")
    pg.add_argument("--overwrite", action="store_true")
    pg.add_argument("--json", action="store_true")

    args = p.parse_args()
    if args.cmd == "search":
        rows = search_assets(args.query, args.asset_type, args.category, args.limit)
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            print("Powered by Poly Haven (CC0)")
            for r in rows:
                tags = ",".join(r["tags"])
                print(f"{r['id']} | {r['type']} | dl={r['downloads']} | {r['name']} [{tags}]")
    elif args.cmd == "files":
        summary, _ = list_asset_files(args.asset_id)
        print(json.dumps(summary, indent=2))
    elif args.cmd == "get":
        res = fetch_asset(args.asset_id, res=args.res, fmt=args.fmt, out_dir=(args.out or None), overwrite=args.overwrite)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"asset: {res['asset_id']} ({res['format']} @ {res['resolution']})")
            print(f"primary: {res['primary_file']}")
            print(f"dir: {res['dir']} (downloaded={res['downloaded']}, cached={res['cached']}, {res['total_bytes']}B)")
            print(f"source: {res['source']} | {res['attribution']}")


if __name__ == "__main__":
    main()
