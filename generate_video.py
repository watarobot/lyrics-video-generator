#!/usr/bin/env python3
"""
Lyrics Video Generator
MP3 + SRT + 背景画像 から歌詞付き動画を生成するツール
"""

import argparse
import io
import re
import subprocess
import shutil
import sys
import tempfile
from pathlib import Path

# Windows環境でのUTF-8出力を保証
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


# エフェクトプリセット
EFFECT_PRESETS = {
    "neon_cyan": {
        "description": "シアンのネオングロー + フェードイン/アウト",
        "primary": "&H00FFFFFF",
        "outline": "&H00FFFF00",
        "blur": 3,
        "border": 4,
        "fade_in": 300,
        "fade_out": 300,
    },
    "neon_magenta": {
        "description": "マゼンタのネオングロー + フェードイン/アウト",
        "primary": "&H00FFFFFF",
        "outline": "&HFF00FF00",
        "blur": 3,
        "border": 4,
        "fade_in": 300,
        "fade_out": 300,
    },
    "neon_green": {
        "description": "グリーンのネオングロー + フェードイン/アウト",
        "primary": "&H00FFFFFF",
        "outline": "&H0000FF00",
        "blur": 3,
        "border": 4,
        "fade_in": 300,
        "fade_out": 300,
    },
    "soft_white": {
        "description": "ソフトな白文字 + フェードイン/アウト",
        "primary": "&H00FFFFFF",
        "outline": "&H00000000",
        "blur": 1,
        "border": 2,
        "fade_in": 500,
        "fade_out": 500,
    },
    "fire": {
        "description": "炎のようなオレンジグロー",
        "primary": "&H00FFFFFF",
        "outline": "&H000080FF",
        "blur": 4,
        "border": 5,
        "fade_in": 200,
        "fade_out": 400,
    },
}


def find_ffmpeg():
    """FFmpegの実行パスを見つける"""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg, shutil.which("ffprobe")
    # Windows: よくあるインストール先を探す
    common_paths = [
        Path.home() / "ffmpeg" / "bin" / "ffmpeg.exe",
        Path("C:/ffmpeg/bin/ffmpeg.exe"),
    ]
    # winget経由のインストール先を探す
    winget_dir = Path.home() / "ffmpeg"
    if winget_dir.exists():
        for p in winget_dir.rglob("ffmpeg.exe"):
            probe = p.parent / "ffprobe.exe"
            return str(p), str(probe) if probe.exists() else None
    for p in common_paths:
        if p.exists():
            probe = p.parent / "ffprobe.exe"
            return str(p), str(probe) if probe.exists() else None
    return None, None


def get_duration(ffprobe, audio_path):
    """音声ファイルの長さを取得"""
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True
    )
    return float(result.stdout.strip())


def get_image_size(ffprobe, image_path):
    """画像のサイズを取得"""
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height",
         "-of", "csv=p=0", str(image_path)],
        capture_output=True, text=True
    )
    w, h = result.stdout.strip().split(",")
    return int(w), int(h)


def parse_srt(srt_path):
    """SRTファイルをパースしてエントリのリストを返す"""
    content = Path(srt_path).read_text(encoding="utf-8")
    entries = []
    blocks = re.split(r"\n\s*\n", content.strip())
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        time_match = re.match(
            r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})",
            lines[1]
        )
        if not time_match:
            continue
        start = time_match.group(1).replace(",", ".")
        end = time_match.group(2).replace(",", ".")
        text = "\n".join(lines[2:])
        # HTMLタグを除去
        text = re.sub(r"</?[^>]+>", "", text)
        entries.append({"start": start, "end": end, "text": text})
    return entries


def srt_time_to_ass(srt_time):
    """SRT時間形式 (HH:MM:SS.mmm) をASS形式 (H:MM:SS.cc) に変換"""
    parts = re.match(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})", srt_time)
    h, m, s, ms = parts.groups()
    centisec = int(ms) // 10
    return f"{int(h)}:{m}:{s}.{centisec:02d}"


def generate_ass(srt_path, output_path, width, height, effect="neon_cyan",
                 font_name="Yu Gothic UI", font_size=32):
    """SRTからエフェクト付きASSファイルを生成"""
    preset = EFFECT_PRESETS.get(effect, EFFECT_PRESETS["neon_cyan"])
    entries = parse_srt(srt_path)

    ass_content = f"""[Script Info]
Title: Lyrics Video
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyrics,{font_name},{font_size},{preset['primary']},&H000000FF,{preset['outline']},&H80000000,-1,0,0,0,100,100,1,0,1,{preset['border']},0,2,20,20,40

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for entry in entries:
        start = srt_time_to_ass(entry["start"])
        end = srt_time_to_ass(entry["end"])
        text = entry["text"].replace("\n", "\\N")
        fade = f"\\fad({preset['fade_in']},{preset['fade_out']})"
        blur = f"\\blur{preset['blur']}"
        border_color = f"\\3c{preset['outline']}"
        border_size = f"\\bord{preset['border']}"
        override = f"{{{fade}{blur}{border_color}{border_size}}}"
        ass_content += f"Dialogue: 0,{start},{end},Lyrics,,0,0,0,,{override}{text}\n"

    Path(output_path).write_text(ass_content, encoding="utf-8")
    return output_path


def generate_video(mp3_path, srt_path, image_path, output_path,
                   effect="neon_cyan", font_name="Yu Gothic UI", font_size=32):
    """歌詞付き動画を生成"""
    ffmpeg, ffprobe = find_ffmpeg()
    if not ffmpeg:
        print("Error: FFmpegが見つかりません。インストールしてください。")
        print("  Windows: winget install Gyan.FFmpeg")
        print("  macOS:   brew install ffmpeg")
        print("  Linux:   sudo apt install ffmpeg")
        sys.exit(1)

    mp3_path = Path(mp3_path).resolve()
    srt_path = Path(srt_path).resolve()
    image_path = Path(image_path).resolve()
    output_path = Path(output_path).resolve()

    for p in [mp3_path, srt_path, image_path]:
        if not p.exists():
            print(f"Error: ファイルが見つかりません: {p}")
            sys.exit(1)

    # 画像サイズを取得
    width, height = get_image_size(ffprobe, image_path)
    # 偶数に調整（libx264の要件）
    width = width + (width % 2)
    height = height + (height % 2)

    # ASS字幕ファイルを生成
    with tempfile.NamedTemporaryFile(suffix=".ass", delete=False, mode="w") as tmp:
        ass_path = tmp.name
    generate_ass(srt_path, ass_path, width, height, effect, font_name, font_size)

    # パスをFFmpeg用にエスケープ
    ass_escaped = ass_path.replace("\\", "/").replace(":", "\\:")

    print(f"Generating video...")
    print(f"  Audio:  {mp3_path}")
    print(f"  Lyrics: {srt_path}")
    print(f"  Image:  {image_path}")
    print(f"  Effect: {effect} - {EFFECT_PRESETS.get(effect, {}).get('description', '')}")
    print(f"  Output: {output_path}")

    cmd = [
        ffmpeg, "-y",
        "-loop", "1", "-i", str(image_path),
        "-i", str(mp3_path),
        "-vf", f"pad=ceil(iw/2)*2:ceil(ih/2)*2,ass='{ass_escaped}'",
        "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=False)
    # 一時ファイルを削除
    Path(ass_path).unlink(missing_ok=True)

    if result.returncode != 0:
        print("Error: FFmpegでエラーが発生しました")
        print(result.stderr.decode("utf-8", errors="replace"))
        sys.exit(1)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    duration = get_duration(ffprobe, mp3_path)
    minutes = int(duration // 60)
    seconds = int(duration % 60)
    print(f"Done! {size_mb:.1f}MB, {minutes}:{seconds:02d}")


def main():
    parser = argparse.ArgumentParser(
        description="MP3 + SRT + 背景画像 から歌詞付き動画を生成"
    )
    parser.add_argument("mp3", help="MP3音声ファイルのパス")
    parser.add_argument("srt", help="SRT字幕ファイルのパス")
    parser.add_argument("image", help="背景画像ファイルのパス (jpg/png)")
    parser.add_argument("-o", "--output", default="output.mp4",
                        help="出力ファイルのパス (default: output.mp4)")
    parser.add_argument("-e", "--effect", default="neon_cyan",
                        choices=list(EFFECT_PRESETS.keys()),
                        help="エフェクトプリセット (default: neon_cyan)")
    parser.add_argument("--font", default="Yu Gothic UI",
                        help="フォント名 (default: Yu Gothic UI)")
    parser.add_argument("--font-size", type=int, default=32,
                        help="フォントサイズ (default: 32)")
    parser.add_argument("--list-effects", action="store_true",
                        help="利用可能なエフェクトを一覧表示")

    args = parser.parse_args()

    if args.list_effects:
        print("Available effects:")
        for name, preset in EFFECT_PRESETS.items():
            print(f"  {name:16s} - {preset['description']}")
        sys.exit(0)

    generate_video(args.mp3, args.srt, args.image, args.output,
                   args.effect, args.font, args.font_size)


if __name__ == "__main__":
    main()
