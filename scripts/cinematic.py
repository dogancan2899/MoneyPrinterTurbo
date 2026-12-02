"""Sinema görünümü son işleme.

MoneyPrinterTurbo'nun ürettiği videoya film havası verir ve başına/sonuna
jenerik ekler. Yalnızca ffmpeg kullanır, tek geçişte kodlar:

  - renk ayarı (turkuaz gölgeler, sıcak ışıklar), hafif kontrast
  - film greni ve vinyet
  - 2.39:1 sinema kadrajı (üst/alt siyah bantlar)
  - açılış jeneriği (dizi adı, bölüm adı) ve kapanış kartı, efekt sesleriyle

Örnek:
  python scripts/cinematic.py --input final-1.mp4 --output bolum.mp4 \
      --series "Ormanın Kızıl Kuyruğu" --episode "1. Bölüm" --title "Tilkinin Bir Günü"
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

FPS = 30
INTRO = 7.0
OUTRO = 5.0
GOLD = "0xE9C98B"


def find_font(candidates: list[str]) -> str:
    """İlk bulunan fontun dosya yolunu döndürür (fc-match ile)."""
    for name in candidates:
        try:
            path = subprocess.run(
                ["fc-match", "-f", "%{file}", name],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            continue
        family = name.split(":")[0].replace(" ", "").lower()
        if path and family in os.path.basename(path).replace(" ", "").lower():
            return path
    raise SystemExit(f"font bulunamadı: {candidates}")


def probe(path: str) -> tuple[int, int, float, bool]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height:format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True,
    ).stdout
    info = json.loads(out)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    return int(video["width"]), int(video["height"]), float(info["format"]["duration"]), has_audio


def tr_upper(text: str) -> str:
    """Türkçe büyük harf: i -> İ, ı -> I."""
    return text.replace("i", "İ").replace("ı", "I").upper()


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_SANS = os.path.join(ROOT, "resource", "fonts", "BeVietnamPro-Medium.ttf")


def text_file(tmp: str, name: str, text: str) -> str:
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    # ffmpeg filtre sözdiziminde ':' ve '\' kaçış ister
    return path.replace("\\", "/").replace(":", r"\:")


def fade_alpha(start: float, fade: float, end: float) -> str:
    """start'ta belirip end'de kaybolan yazı için alpha ifadesi."""
    return (
        f"'if(lt(t,{start}),0,if(lt(t,{start + fade}),(t-{start})/{fade},"
        f"if(lt(t,{end - fade}),1,max(0,({end}-t)/{fade}))))'"
    )


def film_look(bar: int) -> str:
    """Her bölüme uygulanan ortak film görünümü filtreleri."""
    return (
        "eq=contrast=1.07:saturation=0.92:gamma=0.98,"
        "colorbalance=rs=-0.04:bs=0.05:rh=0.05:gh=0.01:bh=-0.04,"
        "vignette=angle=PI/5,"
        "noise=alls=7:allf=t+u,"
        f"drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill,"
        f"drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill"
    )


def build(args: argparse.Namespace) -> None:
    width, height, duration, has_audio = probe(args.input)
    bar = max(0, round((height - width / 2.39) / 2))
    serif = args.serif_font or find_font(["Cardo:bold", "EB Garamond:bold", "DejaVu Serif:bold"])
    sans = args.sans_font or (REPO_SANS if os.path.exists(REPO_SANS) else find_font(["DejaVu Sans"]))
    tmp = tempfile.mkdtemp(prefix="cinematic-")
    try:
        t_series = text_file(tmp, "series.txt", tr_upper(args.series))
        t_episode = text_file(tmp, "episode.txt", args.episode)
        t_title = text_file(tmp, "title.txt", args.title)
        t_next = text_file(tmp, "next.txt", args.outro_text)
        s_big = round(height * 0.105)
        s_mid = round(height * 0.045)
        s_small = round(height * 0.030)
        look = film_look(bar)
        def draw(font: str, text: str, size: int, y: str, color: str, alpha: str) -> str:
            return (
                f"drawtext=fontfile='{font}':textfile='{text}':fontsize={size}:"
                f"fontcolor={color}:x=(w-text_w)/2:y={y}:alpha={alpha}"
            )

        intro_v = (
            f"color=c=0x050406:s={width}x{height}:r={FPS}:d={INTRO},"
            + draw(sans, t_series, s_small, f"h/2-{round(height * 0.16)}", "0xBFB6A6", fade_alpha(0.6, 0.9, INTRO - 0.2)) + ","
            + draw(serif, t_title, s_big, "(h-text_h)/2", GOLD, fade_alpha(1.6, 1.0, INTRO - 0.2)) + ","
            + draw(sans, t_episode, s_mid, f"h/2+{round(height * 0.10)}", "0xE8E1D4", fade_alpha(3.0, 0.8, INTRO - 0.2)) + ","
            + f"drawbox=x=(iw-{round(width * 0.22)})/2:y=ih/2+{round(height * 0.085)}:w={round(width * 0.22)}:h=2:"
            + f"color={GOLD}@0.6:t=fill:enable='between(t,2.2,{INTRO - 0.6})',"
            + look + ",format=yuv420p,setsar=1[iv]"
        )
        intro_a = (
            "aevalsrc='0.55*sin(2*PI*46*t)*exp(-1.1*max(t-1.6,0))*gte(t,1.6)"
            "+0.12*sin(2*PI*110*t)*min(t/3,1)*max(0,(7-t)/7)"
            "+0.06*sin(2*PI*880*t)*exp(-0.9*max(t-1.6,0))*gte(t,1.6)'"
            f":s=44100:d={INTRO},aformat=channel_layouts=stereo[ia]"
        )
        fade_out_at = max(0.0, duration - 1.0)
        main_v = (
            f"[0:v]fps={FPS},scale={width}:{height},setsar=1,{look},"
            f"fade=t=in:st=0:d=1,fade=t=out:st={fade_out_at:.2f}:d=1,format=yuv420p[mv]"
        )
        if has_audio:
            main_a = (
                f"[0:a]aresample=44100,aformat=channel_layouts=stereo,"
                f"afade=t=in:st=0:d=1,afade=t=out:st={fade_out_at:.2f}:d=1[ma]"
            )
        else:
            main_a = f"anullsrc=r=44100:cl=stereo:d={duration:.3f}[ma]"
        outro_v = (
            f"color=c=0x050406:s={width}x{height}:r={FPS}:d={OUTRO},"
            + draw(serif, t_next, s_mid, "(h-text_h)/2", "0xE8E1D4", fade_alpha(0.4, 0.8, OUTRO - 0.1)) + ","
            + draw(sans, t_series, s_small, f"h/2+{round(height * 0.08)}", GOLD, fade_alpha(1.0, 0.8, OUTRO - 0.1)) + ","
            + look + ",format=yuv420p,setsar=1[ov]"
        )
        outro_a = (
            "aevalsrc='0.08*(sin(2*PI*220*t)+sin(2*PI*277.2*t)+sin(2*PI*329.6*t))"
            f"*min(t/1.5,1)*max(0,({OUTRO}-t)/{OUTRO})':s=44100:d={OUTRO},"
            "aformat=channel_layouts=stereo[oa]"
        )
        graph = ";".join([
            intro_v, intro_a, main_v, main_a, outro_v, outro_a,
            "[iv][ia][mv][ma][ov][oa]concat=n=3:v=1:a=1[v][a]",
        ])
        out_dir = os.path.dirname(os.path.abspath(args.output))
        os.makedirs(out_dir, exist_ok=True)
        tmp_out = os.path.join(out_dir, "." + os.path.basename(args.output) + ".part.mp4")
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", args.input, "-filter_complex", graph,
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", tmp_out,
        ]
        subprocess.run(cmd, check=True)
        os.replace(tmp_out, args.output)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--series", required=True, help="dizi adı")
    p.add_argument("--episode", required=True, help='örn. "1. Bölüm"')
    p.add_argument("--title", required=True, help="bölüm adı")
    p.add_argument("--outro-text", default="Bir sonraki bölümde görüşmek üzere")
    p.add_argument("--serif-font", default=None, help="başlık fontu (.ttf); boşsa otomatik")
    p.add_argument("--sans-font", default=None, help="yardımcı yazı fontu (.ttf); boşsa otomatik")
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--preset", default="veryfast")
    args = p.parse_args(argv)
    build(args)
    print(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
