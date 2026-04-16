#!/usr/bin/env python3
"""
TikTok → Anki 听力卡片制作脚本
用法: python process_video.py <video_file> <srt_file> [选项]

依赖: pip install genanki
系统依赖: ffmpeg (brew install ffmpeg)
"""

import re
import os
import csv
import sys
import shutil
import argparse
import subprocess
from pathlib import Path
from datetime import timedelta

try:
    import genanki
except ImportError:
    print("请先安装 genanki: pip install genanki")
    sys.exit(1)


# ─── SRT 解析 ──────────────────────────────────────────────────────────────────

def parse_srt(srt_path: str) -> list[dict]:
    """解析 SRT 文件，返回字幕段落列表"""
    with open(srt_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        r"(\d+)\s*\n"
        r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*\n"
        r"([\s\S]*?)(?=\n\s*\n\d+\s*\n|\Z)",
        re.MULTILINE
    )

    segments = []
    for m in pattern.finditer(content):
        index = int(m.group(1))
        start = srt_time_to_seconds(m.group(2))
        end = srt_time_to_seconds(m.group(3))
        text = m.group(4).strip().replace("\n", " ")
        segments.append({"index": index, "start": start, "end": end, "text": text})

    return segments


def srt_time_to_seconds(time_str: str) -> float:
    """把 00:01:23,456 转成秒数"""
    time_str = time_str.replace(",", ".")
    parts = time_str.split(":")
    h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
    return h * 3600 + m * 60 + s


def seconds_to_label(seconds: float) -> str:
    """把秒数转成 1m23s 形式，用于文件命名"""
    td = timedelta(seconds=int(seconds))
    total_seconds = int(td.total_seconds())
    m, s = divmod(total_seconds, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}h{m:02d}m{s:02d}s"
    elif m > 0:
        return f"{m}m{s:02d}s"
    else:
        return f"{s}s"


# ─── 视频转换 ──────────────────────────────────────────────────────────────────

def split_and_convert(video_path: str, segments: list[dict], output_dir: str, video_stem: str,
                      trim_end: float = 0.0, trim_start: float = 0.0) -> list[dict]:
    """
    流程：
      1. 用 -c copy 从源 mp4 精准切片（mp4 关键帧密，切片误差极小）
      2. 每个 mp4 片段单独转为 webm（VP9/Opus）
      3. 删除中间 mp4 片段，只保留 webm
    trim_start: 每段开头跳过的秒数（默认 0），可用于去掉上一句的尾音
    trim_end:   每段结尾缩短的秒数（默认 0），避免播到下一句的画面
    """
    os.makedirs(output_dir, exist_ok=True)
    results = []
    total = len(segments)

    for seg in segments:
        idx      = seg["index"]
        start    = seg["start"] + trim_start
        end      = seg["end"]
        duration = max(0.1, end - start - trim_end)  # 缩短结尾，至少保留 0.1 秒

        start_label = seconds_to_label(start)
        end_label   = seconds_to_label(end)
        base_name   = f"{video_stem}_{idx:03d}_{start_label}-{end_label}"
        mp4_name    = base_name + ".mp4"
        webm_name   = base_name + ".webm"
        mp4_path    = os.path.join(output_dir, mp4_name)
        webm_path   = os.path.join(output_dir, webm_name)

        print(f"  [{idx}/{total}] {base_name}")

        # ── 步骤1：mp4 流复制切片（精准，毫秒级完成）──
        cmd_cut = [
            "ffmpeg", "-y",
            "-ss", str(start), "-i", video_path, "-t", str(duration),
            "-c", "copy",
            mp4_path, "-loglevel", "error"
        ]
        mp4_ok = _run_ffmpeg(cmd_cut, mp4_path)

        webm_ok = False
        if mp4_ok:
            # ── 步骤2：mp4 片段 → webm（360k）──
            cmd_conv = [
                "ffmpeg", "-y",
                "-i", mp4_path,
                "-vf", "scale=360:-1",
                "-c:v", "libvpx-vp9", "-b:v", "300k", "-crf", "40", "-speed", "4",
                "-c:a", "libopus", "-b:a", "32k", "-ac", "1",
                webm_path, "-loglevel", "error"
            ]
            webm_ok = _run_ffmpeg(cmd_conv, webm_path)

            # ── 步骤3：删除中间 mp4 ──
            try:
                os.remove(mp4_path)
            except OSError:
                pass

        results.append({
            "index":     idx,
            "webm_name": webm_name if webm_ok else None,
            "webm_path": webm_path if webm_ok else None,
            "filename":  webm_name if webm_ok else None,
            "start": start, "end": end, "text": seg["text"],
        })

    return results


def _run_ffmpeg(cmd: list, out_path: str) -> bool:
    """运行 ffmpeg 命令，返回是否成功"""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"    ⚠️  ffmpeg 错误 ({out_path}): {result.stderr[:200]}")
        return False
    return True


# ─── 生成索引 CSV ──────────────────────────────────────────────────────────────

def write_index_csv(results: list[dict], csv_path: str):
    """生成片段命名索引 CSV，方便之后制作其他类型的卡"""
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["index", "filename", "start", "end", "text"])
        writer.writeheader()
        for r in results:
            writer.writerow({
                "index": r["index"],
                "filename": r["filename"] or "ERROR",
                "start": f"{r['start']:.3f}",
                "end": f"{r['end']:.3f}",
                "text": r["text"],
            })
    print(f"\n✅ 索引 CSV 已写入: {csv_path}")


# ─── 复制到 Anki 媒体库 ────────────────────────────────────────────────────────

def get_anki_media_dir() -> str:
    """获取 macOS 上 Anki 默认媒体库路径（取第一个找到的 collection.media）"""
    base = Path.home() / "Library" / "Application Support" / "Anki2"
    if not base.exists():
        return None
    media_dirs = list(base.glob("*/collection.media"))
    if not media_dirs:
        return None
    for d in media_dirs:
        if "backup" not in str(d).lower():
            return str(d)
    return str(media_dirs[0])


def copy_to_anki_media(results: list[dict], media_dir: str):
    """把 webm 片段复制到 Anki 媒体库，同时复制到本地 'New Media Is Here' 文件夹"""
    # 创建本地备份文件夹
    local_backup_dir = "New Media Is Here"
    os.makedirs(local_backup_dir, exist_ok=True)
    
    copied = 0
    for r in results:
        path = r.get("webm_path")
        if path and os.path.exists(path):
            # 复制到 Anki 媒体库
            shutil.copy2(path, os.path.join(media_dir, os.path.basename(path)))
            # 同时复制到本地备份文件夹
            shutil.copy2(path, os.path.join(local_backup_dir, os.path.basename(path)))
            copied += 1
    print(f"✅ 已复制 {copied} 个文件到 Anki 媒体库: {media_dir}")
    print(f"✅ 已复制 {copied} 个文件到本地备份文件夹: {local_backup_dir}")


# ─── 生成 Anki 卡片（.apkg）─────────────────────────────────────────────────────

# ⚠️  如果你改动了 fields 列表（数量/顺序/名称），必须同步修改 MODEL_ID，
#     否则 Anki 会把新模型当作旧模型的"更新"，字段不匹配时静默丢弃所有笔记。
# 当前版本：webm-only，无 SoundRef，打码层由 JS 动态定位
MODEL_ID = 1735000005   # ← 每次改 fields 结构时递增
DECK_ID  = 1735000006

# ── 正面模板 ──────────────────────────────────────────────────────────────────
# 说明：
#   - SoundRef 已移除：[sound:] 标签会被 Anki 桌面端自动触发 mpv，导致双重播放
#     video 标签的 src 已被媒体扫描器识别，无需额外登记
#   - 打码层位置由 JS 动态计算：
#     object-fit:contain 时视频实际渲染区域可能小于 .video-box（上下有黑边），
#     MaskTop/MaskLeft 是相对视频画面的百分比，JS 负责换算成相对 box 的 px
FRONT_TEMPLATE = """
<div class="card-wrap">
  <div class="video-box">
    <video id="vid" playsinline webkit-playsinline>
      <source src="{{text:VideoFile}}" type="video/webm">
    </video>
    <div class="blur-mask" id="blur-mask" data-left="{{MaskLeft}}" data-top="{{MaskTop}}" data-width="{{MaskWidth}}" data-height="{{MaskHeight}}"></div>
  </div>

  <div class="subtitle hidden">{{Subtitle}}</div>

  <div class="speed-bar">
    <span class="speed-label">速度</span>
    <div class="speed-btn" onclick="setSpeed(0.5, this)">0.5x</div>
    <div class="speed-btn" onclick="setSpeed(0.75, this)">0.75x</div>
    <div class="speed-btn active" onclick="setSpeed(1.0, this)">1x</div>
    <div class="speed-btn" onclick="setSpeed(1.25, this)">1.25x</div>
    <div class="speed-btn" onclick="setSpeed(1.5, this)">1.5x</div>
  </div>
  <div class="replay-btn" onclick="replayVideo()">↺ 重播</div>
</div>

<script>
// 标志位：背面时设为 true，positionMask 不再强制显示 mask
window._maskHidden = false;

function parsePct(val, ref) {
  val = val.trim();
  if (val.endsWith('%'))  return parseFloat(val) / 100;
  if (val.endsWith('px')) return parseFloat(val) / ref;
  return parseFloat(val) / ref;
}

function positionMask() {
  var vid  = document.getElementById('vid');
  var mask = document.getElementById('blur-mask');
  if (!vid || !mask) return;

  var boxW = vid.offsetWidth;
  var boxH = vid.offsetHeight;
  var vW   = vid.videoWidth  || boxW;
  var vH   = vid.videoHeight || boxH;

  var scale   = Math.min(boxW / vW, boxH / vH);
  var renderW = vW * scale;
  var renderH = vH * scale;
  var offsetX = (boxW - renderW) / 2;
  var offsetY = (boxH - renderH) / 2;

  var mL = parsePct(mask.dataset.left,   renderW) * renderW + offsetX;
  var mT = parsePct(mask.dataset.top,    renderH) * renderH + offsetY;
  var mW = parsePct(mask.dataset.width,  renderW) * renderW;
  var mH = parsePct(mask.dataset.height, renderH) * renderH;

  mask.style.left   = mL + 'px';
  mask.style.top    = mT + 'px';
  mask.style.width  = mW + 'px';
  mask.style.height = mH + 'px';

  // 只在正面（未被标记为隐藏时）才显示
  if (!window._maskHidden) {
    mask.style.display = 'block';
  }
}

function playVideo() {
  var vid = document.getElementById('vid');
  if (!vid) return;
  vid.currentTime = 0;
  vid.play().catch(function(){});
}
function replayVideo() { playVideo(); }
function setSpeed(s, btn) {
  var vid = document.getElementById('vid');
  if (vid) vid.playbackRate = s;
  document.querySelectorAll('.speed-btn').forEach(function(b) { b.classList.remove('active'); });
  if (btn) btn.classList.add('active');
}

function init() {
  var vid = document.getElementById('vid');
  if (!vid) return;
  if (vid.readyState >= 1) {
    positionMask();
  } else {
    vid.addEventListener('loadedmetadata', positionMask, {once: true});
  }
  window.addEventListener('resize', positionMask);
  setTimeout(function() { playVideo(); }, 25);
}

if (typeof onShownHook !== 'undefined') {
  onShownHook.push(init);
} else {
  init();
}
</script>
""".strip()

# ── 背面模板 ──────────────────────────────────────────────────────────────────
BACK_TEMPLATE = """
{{FrontSide}}
<hr id="answer">

<div class="subtitle revealed">{{Subtitle}}</div>

<script>
(function() {
  // 设标志位，让 positionMask() 之后的调用不再重新显示 mask
  window._maskHidden = true;
  // 立即隐藏
  var mask = document.getElementById('blur-mask');
  if (mask) mask.style.display = 'none';

  var vid = document.getElementById('vid');
  if (!vid) return;
  vid.currentTime = 0;
  vid.play().catch(function(){});
})();
</script>
""".strip()

CARD_CSS = """
/* ── 防左右滚动 ── */
html, body {
  overflow-x: hidden;
  max-width: 100%;
}

/* ── 整体 ── */
.card, body {
  background: #0f0f0f;
  color: #f0f0f0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  margin: 0; padding: 0;
  box-sizing: border-box;
}

.card-wrap {
  width: 100%;
  max-width: 480px;
  margin: 0 auto;
  padding: 8px 12px 16px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

/* ── 视频区：限高，宽度自适应 ── */
/* 视频高度最多占屏幕高度的 58%，宽度由 9:16 比例反推，不超过容器宽度 */
.video-box {
  position: relative;
  /* 高度限制：移动端屏幕留出 buttons + 字幕的空间 */
  height: min(58vh, calc(100vw * 16 / 9));
  /* 宽度由高度按 9:16 反推，不超过容器 */
  width: min(100%, calc(58vh * 9 / 16));
  border-radius: 14px;
  overflow: hidden;
  background: #000;
  flex-shrink: 0;
}

.video-box video {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

/* ── 毛玻璃打码层 ── */
.blur-mask {
  position: absolute;
  display: none; /* 初始隐藏，由 JS positionMask() 设为 block */
  backdrop-filter: blur(18px) brightness(0.95);
  -webkit-backdrop-filter: blur(18px) brightness(0.95);
  background: rgba(255,255,255,0.08);
  border-radius: 6px;
  pointer-events: none;
  z-index: 10;
}

/* ── 字幕 ── */
.subtitle {
  width: 100%;
  max-width: 100%;
  text-align: center;
  font-size: 15px;
  line-height: 1.6;
  padding: 6px 12px;
  border-radius: 10px;
  box-sizing: border-box;
  word-break: break-word;
  overflow-wrap: break-word;
}

.subtitle.hidden {
  display: none;
}

.subtitle.revealed {
  color: #f5f5f5;
  background: rgba(255,255,255,0.07);
  border: 1px solid rgba(255,255,255,0.1);
  animation: fadeIn 0.4s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* ── 倍速条 ── */
.speed-bar {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  justify-content: center;
  max-width: 100%;
}

.speed-label {
  font-size: 11px;
  color: #888;
  margin-right: 2px;
}

.speed-btn {
  padding: 4px 10px;
  border-radius: 20px;
  border: 1px solid #333;
  background: #1a1a1a;
  color: #aaa;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s;
  user-select: none;
  white-space: nowrap;
}

.speed-btn:active,
.speed-btn.active {
  background: #e8ff5a;
  color: #000;
  border-color: #e8ff5a;
}

/* ── 重播按钮 ── */
.replay-btn {
  padding: 5px 16px;
  border-radius: 20px;
  border: 1px solid #333;
  background: #1a1a1a;
  color: #888;
  font-size: 13px;
  cursor: pointer;
  user-select: none;
  transition: all 0.15s;
  white-space: nowrap;
}

.replay-btn:active {
  background: #2a2a2a;
  color: #ccc;
}
""".strip()


def build_anki_deck(results: list[dict], deck_name: str, apkg_path: str,
                    mask_left="5%", mask_top="75%", mask_width="90%", mask_height="0%"):
    """
    生成 .apkg 文件。
    mask_* 参数作为默认打码位置，制卡时写入每张卡的 field，之后可在 Anki 里逐张修改。
    """
    model = genanki.Model(
        MODEL_ID,
        "TikTok Listening",
        fields=[
            {"name": "VideoFile"},    # 完整文件名（含 .webm 扩展名）
            {"name": "Subtitle"},
            {"name": "Source"},
            {"name": "MaskLeft"},
            {"name": "MaskTop"},
            {"name": "MaskWidth"},
            {"name": "MaskHeight"},
        ],
        templates=[
            {
                "name": "Listen Tiktok",
                "qfmt": FRONT_TEMPLATE,
                "afmt": BACK_TEMPLATE,
            }
        ],
        css=CARD_CSS,
    )

    deck = genanki.Deck(DECK_ID, deck_name)
    notes_added = 0

    for r in results:
        if not r["webm_name"]:
            continue

        webm_name = r["webm_name"]

        note = genanki.Note(
            model=model,
            fields=[
                webm_name,               # VideoFile（含扩展名，模板直接用）
                r["text"],               # Subtitle
                r.get("source", ""),     # Source
                mask_left, mask_top, mask_width, mask_height,
            ],
            guid=genanki.guid_for(webm_name),
        )
        deck.add_note(note)
        notes_added += 1

    package = genanki.Package(deck)
    package.write_to_file(apkg_path)
    print(f"✅ 已生成 {notes_added} 张卡片: {apkg_path}")


# ─── 主流程 ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="TikTok 视频 + SRT → Anki 听力卡片",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基础用法（打码位置用默认值）
  python process_video.py --video myvideo.mp4 --srt myvideo.srt

  # 自定义打码位置（根据视频里字幕实际位置调整）
  python process_video.py --video myvideo.mp4 --srt myvideo.srt \\
      --mask-top 78% --mask-height 12%

  # 批处理（读取 name.txt）
  python process_video.py
        """
    )

    # ⭐ 修改：改为可选参数（支持批处理）
    parser.add_argument("--video", help="输入视频文件路径（mp4 或其他 ffmpeg 支持的格式）")
    parser.add_argument("--srt",   help="SRT 字幕文件路径")

    parser.add_argument("--output-dir",  default="./clips", help="片段输出目录 (默认 ./clips)")
    parser.add_argument("--deck-name",   default=None, help="Anki 牌组名（默认自动用视频文件名生成）")
    parser.add_argument("--no-copy",     action="store_true", help="不自动复制到 Anki 媒体库")
    parser.add_argument("--no-apkg",     action="store_true", help="不生成 .apkg 文件")

    parser.add_argument("--trim-end",      default=0.0, type=float)
    parser.add_argument("--trim-start",    default=0.0, type=float)
    parser.add_argument("--mask-left",     default="5%")
    parser.add_argument("--mask-top",      default="75%")
    parser.add_argument("--mask-width",    default="90%")
    parser.add_argument("--mask-height",   default="0%")

    args = parser.parse_args()
    # ⭐ 新增：从 parameter.txt 读取打码参数
    if os.path.exists("parameter.txt"):
        with open("parameter.txt", "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

        params_updated = {}
        
        for line in lines:
            if "=" in line:
                # 格式2：key=value
                key, val = line.split("=", 1)
                key = key.strip().lower()
                val = val.strip()

                if key == "mask-left":
                    args.mask_left = val
                    params_updated["mask_left"] = val
                elif key == "mask-top":
                    args.mask_top = val
                    params_updated["mask_top"] = val
                elif key == "mask-width":
                    args.mask_width = val
                    params_updated["mask_width"] = val
                elif key == "mask-height":
                    args.mask_height = val
                    params_updated["mask_height"] = val
            else:
                # 格式1：空格分隔的单行（顺序: top left width height）
                parts = line.split()
                if len(parts) >= 4:
                    # 顺序: mask-top mask-left mask-width mask-height
                    args.mask_top    = parts[0]
                    args.mask_left   = parts[1]
                    args.mask_width  = parts[2]
                    args.mask_height = parts[3]
                    params_updated["mask_top"]    = parts[0]
                    params_updated["mask_left"]   = parts[1]
                    params_updated["mask_width"]  = parts[2]
                    params_updated["mask_height"] = parts[3]

        if params_updated:
            print("✅ 已从 parameter.txt 读取打码参数:")
            print(f"   mask-top={params_updated.get('mask_top', args.mask_top)}")
            print(f"   mask-left={params_updated.get('mask_left', args.mask_left)}")
            print(f"   mask-width={params_updated.get('mask_width', args.mask_width)}")
            print(f"   mask-height={params_updated.get('mask_height', args.mask_height)}")
        else:
            print("⚠️  parameter.txt 存在但未找到有效参数")

    # ⭐ 新增：支持多视频格式
    VIDEO_EXTS = [".mp4", ".mov", ".mkv", ".avi"]

    def find_video_file(base_name):
        for ext in VIDEO_EXTS:
            candidate = base_name + ext
            if os.path.exists(candidate):
                return candidate
        return None

    # ⭐ 新增：封装单个处理逻辑
    def process_single(video_path, srt_path):
        video_stem = Path(video_path).stem
        clean_name = video_stem.replace("_", " ")
        
        # ⭐ 新增：从 parameter.txt 读取序号，如果存在则加到卡组名前缀
        series_num = ""
        series_num_found = False
        if os.path.exists("parameter.txt"):
            with open("parameter.txt", "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("series-number="):
                        series_num = line.split("=", 1)[1].strip()
                        series_num_found = True
                        break
        
        # 生成卡组名（如有序号，加到最后一层级前面）
        if series_num_found and series_num:
            deck_name  = args.deck_name if args.deck_name else f"Listening::TikTok::{series_num} {clean_name}"
            apkg_path  = f"{series_num} Listen.apkg"
        else:
            deck_name  = args.deck_name if args.deck_name else f"Listening::TikTok::{clean_name}"
            apkg_path  = f"{clean_name} Listen.apkg"

        output_dir = args.output_dir
        csv_path   = os.path.join(output_dir, "output.csv")

        if shutil.which("ffmpeg") is None:
            print("❌ 未找到 ffmpeg，请先安装")
            return

        print(f"\n📂 视频: {video_path}")
        print(f"📄 SRT:  {srt_path}")
        print(f"📁 输出: {output_dir}\n")

        print("── 1. 解析 SRT ──")
        segments = parse_srt(srt_path)
        print(f"   找到 {len(segments)} 个字幕段落")

        print("\n── 2. 分割 & 转换 ──")
        results = split_and_convert(
            video_path, segments, output_dir, video_stem,
            trim_end=args.trim_end, trim_start=args.trim_start
        )

        for r in results:
            r["source"] = video_stem

        print("\n── 3. 生成索引 CSV ──")
        write_index_csv(results, csv_path)

        if not args.no_copy:
            print("\n── 4. 复制到 Anki 媒体库 ──")
            media_dir = get_anki_media_dir()
            if media_dir:
                copy_to_anki_media(results, media_dir)
            else:
                print("⚠️ 未找到 Anki 媒体库")

        if not args.no_apkg:
            print("\n── 5. 生成 Anki 卡片 ──")
            build_anki_deck(
                results, deck_name, apkg_path,
                mask_left=args.mask_left,
                mask_top=args.mask_top,
                mask_width=args.mask_width,
                mask_height=args.mask_height,
            )

        print(f"\n🎉 完成: {video_stem}\n")

    # ⭐ 模式1：单文件
    if args.video and args.srt:
        process_single(args.video, args.srt)

    # ⭐ 模式2：批处理
    else:
        print("📂 批处理模式（读取 name.txt）")

        if not os.path.exists("name.txt"):
            print("❌ 找不到 name.txt")
            return

        with open("name.txt", "r") as f:
            names = [line.strip() for line in f if line.strip()]

        for base_name in names:
            print(f"\n=== 处理: {base_name} ===")

            video_path = find_video_file(base_name)
            # ⭐ 修改：指向 Subtitle_Export 文件夹下的 srt 文件
            # 路径变为：name内容_Subtitle_Export/name内容.srt
            subtitle_folder = f"{base_name}_Subtitle_Export"
            srt_path = os.path.join(subtitle_folder, f"{base_name}.srt")
            # srt_path   = base_name + ".srt"  # 这里是旧的路径逻辑

            if not video_path:
                print(f"❌ 找不到视频: {base_name}")
                continue

            if not os.path.exists(srt_path):
                print(f"❌ 找不到字幕: {srt_path}")
                continue

            process_single(video_path, srt_path)


if __name__ == "__main__":
    main()