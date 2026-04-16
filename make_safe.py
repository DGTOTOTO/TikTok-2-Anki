import csv
import genanki
from pathlib import Path
import random
import os

# 获取物理路径
BASE_DIR = Path(__file__).resolve().parent

def create_safety_deck():
    # 1. 读取视频名称
    name_txt = BASE_DIR / "name.txt"
    if not name_txt.exists(): return
    with open(name_txt, "r", encoding="utf-8") as f:
        video_stem = f.read().strip()
    
    # ⭐ 新增：从 parameter.txt 读取序号
    series_num = ""
    if os.path.exists("parameter.txt"):
        with open("parameter.txt", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("series-number="):
                    series_num = line.split("=", 1)[1].strip()
                    break

    # 2. 读取 CSV (跳过表头，取第二列)
    csv_path = BASE_DIR / "clips" / "output.csv"
    media_files = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader) 
            for row in reader:
                if len(row) > 1: media_files.append(row[1])
    except: return

    # 3. 构建索引文本 (每行一个文件名)
    # 加上 [sound:] 标签是诱导 Anki 导出的关键
    sound_tags = "<br>".join([f"[sound:{f}]" for f in media_files])

    # 4. 卡片样式 (简单直接)
    style = """
    .card { font-family: "Helvetica", "Arial"; text-align: center; background-color: white; }
    .title { font-size: 20px; color: #888; margin-top: 40px; }
    .warning { font-size: 40px; font-weight: bold; color: black; margin: 20px 0; }
    .back-box { background-color: black; color: white; padding: 40px; min-height: 100px; }
    .media-list { 
        font-size: 12px; 
        color: #aaa; 
        text-align: left; 
        display: inline-block; 
        margin-top: 20px;
        opacity: 0.6; /* 半透明效果，看起来专业点 */
    }
    """

    model = genanki.Model(
        random.randrange(1 << 30, 1 << 31),
        'Media Safety Anchor V3',
        fields=[{'name': 'FileName'}, {'name': 'MediaField'}],
        templates=[{
            'name': 'Safety Card',
            'qfmt': '<div class="title">{{FileName}}</div><div class="warning">I Told YOU 👊</div>',
            'afmt': """
            {{FrontSide}}
            <hr id="answer">
            <div class="back-box">
                <div style="font-size: 40px;">☠️</div>
                <div class="media-list">
                    <strong>MEDIA ANCHORS:</strong><br>
                    {{MediaField}}
                </div>
            </div>
            """,
        }],
        css=style
    )

    # 5. 生成 APKG
    deck_name = "未排期::🚨🚨🚨Dont Touch This!🚨🚨🚨"
    deck = genanki.Deck(2059400111, deck_name)
    
    # ⭐ 修改：在卡片正面加序号
    if series_num:
        display_name = f"{series_num} {video_stem}"
    else:
        display_name = video_stem
    
    note = genanki.Note(
        model=model,
        fields=[display_name, sound_tags],
        guid=genanki.guid_for(video_stem)
    )
    deck.add_note(note)

    output_apkg = f"{series_num} Index.apkg"
    genanki.Package(deck).write_to_file(output_apkg)
    print(f"✅ 安全索引卡已生成，已锚定 {len(media_files)} 个媒体文件。")

if __name__ == "__main__":
    create_safety_deck()