# Lyrics Video Generator

MP3 + SRT(字幕) + 背景画像 から、エフェクト付き歌詞動画を生成するツール。

## Features

- SRT字幕ファイルに合わせて歌詞を表示
- 5種類のエフェクトプリセット（ネオングロー、フェードイン/アウトなど）
- フォント・サイズのカスタマイズ
- Python標準ライブラリのみ使用（追加パッケージ不要）

## Requirements

- Python 3.8+
- FFmpeg

### FFmpeg のインストール

```bash
# Windows
winget install Gyan.FFmpeg

# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

## Usage

```bash
# 基本的な使い方
python generate_video.py music.mp3 lyrics.srt background.jpg

# 出力ファイル名を指定
python generate_video.py music.mp3 lyrics.srt background.jpg -o my_video.mp4

# エフェクトを指定
python generate_video.py music.mp3 lyrics.srt background.jpg -e neon_magenta

# フォントとサイズを変更
python generate_video.py music.mp3 lyrics.srt background.jpg --font "Arial" --font-size 40

# 利用可能なエフェクト一覧
python generate_video.py --list-effects dummy dummy dummy
```

## Effect Presets

| プリセット | 説明 |
|-----------|------|
| `neon_cyan` | シアンのネオングロー + フェードイン/アウト (default) |
| `neon_magenta` | マゼンタのネオングロー + フェードイン/アウト |
| `neon_green` | グリーンのネオングロー + フェードイン/アウト |
| `soft_white` | ソフトな白文字 + フェードイン/アウト |
| `fire` | 炎のようなオレンジグロー |

## Input Files

| ファイル | 形式 | 説明 |
|---------|------|------|
| 音声 | MP3, WAV, etc. | FFmpegが対応する音声形式 |
| 字幕 | SRT | 標準的なSRT字幕ファイル |
| 背景画像 | JPG, PNG, etc. | 動画の背景として使用 |

## SRT Format Example

```
1
00:00:00,000 --> 00:00:05,000
最初の歌詞

2
00:00:05,500 --> 00:00:10,000
次の歌詞
```
