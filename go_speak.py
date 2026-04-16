import os
import csv
import sys
from pathlib import Path

try:
    import genanki
except ImportError:
    print("请先安装 genanki: python3 -m pip install genanki")
    sys.exit(1)

# ─── 配置 ───
CSV_PATH = "clips/qwen7b_out.csv"
MODEL_ID = 1955000003  # 再次微调 ID 确保独立
DECK_ID  = 1955000004

# ─── 样式 (保留你最爱的黑绿配色) ───
CARD_CSS = """
html, body { overflow-x: hidden; max-width: 100%; margin: 0; padding: 0; /* 确保 body 没有默认边距 */}
.card, body {
  background: #0f0f0f; color: #f0f0f0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.card-wrap {
  width: 100%; max-width: 480px; margin: 0 auto;
  padding: 20px 12px; display: flex; flex-direction: column;
  align-items: center; gap: 15px; 
  box-sizing: border-box; /* 关键修复：确保 padding 不增加总宽度 */
}
.cn-text {
  font-size: 24px; font-weight: 600; text-align: center;
  color: #e8ff5a; line-height: 1.4; margin-top: 40px; width: 100%;
  box-sizing: border-box; /* 确保文本容器不溢出 */
}
.en-text {
  font-size: 18px; color: #f5f5f5; text-align: center;
  background: rgba(255,255,255,0.07); border-radius: 10px;
  padding: 10px 15px; width: 100%;
  box-sizing: border-box;
}
.video-box {
  position: relative;
  height: min(50vh, calc(100vw * 16 / 9));
  width: min(100%, calc(50vh * 9 / 16));
  border-radius: 14px; overflow: hidden; background: #000;
  box-sizing: border-box;
}
.video-box video { width: 100%; height: 100%; object-fit: contain; }
.speed-bar { display: flex; align-items: center; gap: 5px; justify-content: center; }
.speed-btn {
  padding: 4px 10px; border-radius: 20px; border: 1px solid #333;
  background: #1a1a1a; color: #aaa; font-size: 12px; cursor: pointer;
}
.speed-btn.active { background: #e8ff5a; color: #000; border-color: #e8ff5a; }
.replay-btn {
  padding: 5px 16px; border-radius: 20px; border: 1px solid #333;
  background: #1a1a1a; color: #888; font-size: 13px; cursor: pointer;
}
""".strip()

FRONT_TEMPLATE = """
<div class="card-wrap">
  <div class="cn-text">{{text_cn}}</div>
  <div style="color: #444; font-size: 12px; margin-top: 20px;">💡 请尝试用英文表达</div>
</div>
"""

BACK_TEMPLATE = """
<div class="card-wrap">
  <div class="cn-text" style="font-size: 18px; color: #aaa; margin-top: 0;">{{text_cn}}</div>
  <hr style="width:100%; border:0; border-top:1px solid #333; margin: 10px 0;">
  <div class="en-text">{{text}}</div>
  <div class="video-box">
    <video id="vid" playsinline webkit-playsinline autoplay>
      <source src="{{filename}}" type="video/webm">
    </video>
  </div>
  <div class="speed-bar">
    <div class="speed-btn" onclick="setSpeed(0.5, this)">0.5x</div>
    <div class="speed-btn" onclick="setSpeed(0.75, this)">0.75x</div>
    <div class="speed-btn active" onclick="setSpeed(1.0, this)">1x</div>
    <div class="speed-btn" onclick="setSpeed(1.5, this)">1.5x</div>
  </div>
  <div class="replay-btn" onclick="replayVideo()">↺ 重播</div>
</div>
<script>
var vid = document.getElementById('vid');
function replayVideo() { if(vid){ vid.currentTime = 0; vid.play(); } }
function setSpeed(s, btn) {
  if(vid) vid.playbackRate = s;
  document.querySelectorAll('.speed-btn').forEach(b => b.classList.remove('active'));
  if(btn) btn.classList.add('active');
}
</script>
"""

def get_clean_title(filename):
    """从文件名提取标题：保留数字编号之前的所有部分"""
    parts = filename.split('_')
    title_parts = []
    for p in parts:
        # 如果遇到纯数字编号（如 001, 042），则停止
        if p.isdigit():
            break
        title_parts.append(p)
    return " ".join(title_parts)

def build_deck():
    if not os.path.exists(CSV_PATH):
        print(f"❌ 找不到 CSV: {CSV_PATH}")
        return
    
    # ⭐ 新增：从 parameter.txt 读取序号
    series_num = ""
    if Path("parameter.txt").exists():
        with open("parameter.txt", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("series-number="):
                    series_num = line.split("=", 1)[1].strip()
                    break

    model = genanki.Model(
        MODEL_ID,
        "TikTok Speaking Model",
        fields=[{"name": "filename"}, {"name": "text"}, {"name": "text_cn"}],
        templates=[{"name": "Oral Practice", "qfmt": FRONT_TEMPLATE, "afmt": BACK_TEMPLATE}],
        css=CARD_CSS,
    )

    notes = []
    base_title = "Untitled_Project"

    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [n.strip() for n in reader.fieldnames]
        
        all_rows = list(reader)
        if all_rows:
            # 动态解析标题
            base_title = get_clean_title(all_rows[0]['filename'])
        
        for row in all_rows:
            note = genanki.Note(
                model=model,
                fields=[row['filename'], row['text'], row['text_cn']],
                guid=genanki.guid_for("speaking_" + row['filename'])
            )
            notes.append(note)

    # 设定层级路径（如有序号则加到最后一层级前面）
    if series_num:
        full_deck_path = f"Speaking::TikTok::{series_num} {base_title}"
    else:
        full_deck_path = f"Speaking::TikTok::{base_title}"
    
    my_deck = genanki.Deck(DECK_ID, full_deck_path)
    for n in notes:
        my_deck.add_note(n)

    output_filename = f"{series_num} Speak.apkg"
    genanki.Package(my_deck).write_to_file(output_filename)
    
    print(f"✅ 任务完成！")
    print(f"📂 牌组路径: {full_deck_path}")
    print(f"📦 生成文件: {output_filename}")

if __name__ == "__main__":
    build_deck()