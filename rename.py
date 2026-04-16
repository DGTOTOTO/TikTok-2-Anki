import os
import re

# 支持的视频格式
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".avi")

# 清洗文件名
def clean_name(filename):
    name, ext = os.path.splitext(filename)

    # 1️⃣ 去掉 #tag
    name = re.sub(r"#\w+", "", name)

    # 2️⃣ 去掉 @xxx
    name = re.sub(r"@\w+", "", name)

    # 3️⃣ 去掉 URL（有些 TikTok 会带）
    name = re.sub(r"http\S+", "", name)

    # 4️⃣ 去掉奇怪符号（保留字母数字空格）
    name = re.sub(r"[^a-zA-Z0-9\s]", "", name)

    # 5️⃣ 多空格 → 单空格
    name = re.sub(r"\s+", " ", name).strip()

    # 6️⃣ 空格 → 下划线
    name = name.replace(" ", "_")

    return name, ext


def main():
    files = os.listdir(".")
    
    # 清空 name.txt
    with open("name.txt", "w") as f:
        pass

    for file in files:
        if file.lower().endswith(VIDEO_EXTS):
            new_name, ext = clean_name(file)

            if not new_name:
                print(f"⚠️ 跳过（清洗后为空）: {file}")
                continue

            new_file = new_name + ext

            # 避免重名覆盖
            counter = 1
            while os.path.exists(new_file):
                new_file = f"{new_name}_{counter}{ext}"
                counter += 1

            os.rename(file, new_file)
            print(f"✅ {file} → {new_file}")

            # 写入 name.txt（不带后缀）
            with open("name.txt", "a") as f:
                f.write(os.path.splitext(new_file)[0] + "\n")


if __name__ == "__main__":
    main()