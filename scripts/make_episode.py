"""Bir bölüm dosyasından (episodes/*.json) sinematik dizi bölümü üretir.

Akış:
  1. config.toml'u config.example.toml'dan oluşturur (Pixabay anahtarı ortam
     değişkeninden okunur, gerçek kamera görüntüleri seçilir).
  2. cli.py ile videoyu üretir: hazır senaryo, Pixabay görüntüleri,
     Türkçe Edge TTS seslendirme, altyazı ve müzik.
  3. scripts/cinematic.py ile film görünümü ve jenerikleri ekler.

Kullanım:
  PIXABAY_API_KEY=... python scripts/make_episode.py episodes/bolum-01.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write_config(api_key: str) -> None:
    path = os.path.join(ROOT, "config.toml")
    if os.path.exists(path) and not api_key:
        return  # yerelde elle hazırlanmış config.toml'a dokunma
    with open(os.path.join(ROOT, "config.example.toml"), encoding="utf-8") as fh:
        text = fh.read()
    replacements = {
        r'^video_source = ".*"$': 'video_source = "pixabay"',
        r"^pixabay_api_keys = \[\]$": f"pixabay_api_keys = [{json.dumps(api_key)}]",
        r'^pixabay_video_type = ".*"$': 'pixabay_video_type = "film"',
        r'^subtitle_provider = ".*"$': 'subtitle_provider = "edge"',
    }
    for pattern, value in replacements.items():
        text, n = re.subn(pattern, value, text, count=1, flags=re.M)
        if n != 1:
            raise SystemExit(f"config.example.toml içinde bulunamadı: {pattern}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def slug(text: str) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-z0-9]+", "-", text.translate(table).lower()).strip("-")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episode", help="bölüm dosyası, örn. episodes/bolum-01.json")
    p.add_argument("--output-dir", default=os.path.join(ROOT, "output"))
    p.add_argument("--clip-duration", type=int, default=6, help="her görüntü klibinin en uzun süresi (sn)")
    args = p.parse_args(argv)

    with open(args.episode, encoding="utf-8") as fh:
        ep = json.load(fh)

    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key and not os.path.exists(os.path.join(ROOT, "config.toml")):
        raise SystemExit("PIXABAY_API_KEY ortam değişkeni eksik (GitHub'da Secrets'a ekleyin).")
    write_config(api_key)

    task_id = str(uuid.uuid4())
    cmd = [
        sys.executable, os.path.join(ROOT, "cli.py"),
        "--task-id", task_id,
        "--video-script", ep["script"],
        "--video-terms", ",".join(ep["terms"]),
        "--video-language", "tr-TR",
        "--video-source", "pixabay",
        "--video-aspect", "16:9",
        "--video-concat-mode", "sequential",
        "--match-materials-to-script",
        "--video-transition-mode", "fade-in",
        "--video-clip-duration", str(args.clip_duration),
        "--voice-name", ep.get("voice", "tr-TR-EmelNeural-Female"),
        "--voice-rate", str(ep.get("voice_rate", 0.95)),
        "--bgm-type", "random",
        "--bgm-volume", str(ep.get("bgm_volume", 0.12)),
        "--subtitle-enabled",
        "--font-name", "BeVietnamPro-Medium.ttf",
        "--font-size", "46",
        "--stroke-width", "2",
        "--subtitle-position", "custom",
        "--custom-position", "80",
    ]
    print(f"## video üretiliyor (task {task_id})", flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)

    raw = os.path.join(ROOT, "storage", "tasks", task_id, "final-1.mp4")
    if not os.path.exists(raw):
        raise SystemExit(f"video bulunamadı: {raw}")

    out = os.path.join(args.output_dir, f"{slug(ep['episode'])}-{slug(ep['title'])}.mp4")
    print("## sinema görünümü ekleniyor", flush=True)
    subprocess.run([
        sys.executable, os.path.join(ROOT, "scripts", "cinematic.py"),
        "--input", raw, "--output", out,
        "--series", ep["series"], "--episode", ep["episode"], "--title", ep["title"],
    ], check=True)
    print(f"## hazır: {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
