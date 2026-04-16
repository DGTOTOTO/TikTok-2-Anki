import subprocess
import os
import sys

# --- 自动寻找 whisper-cpp 的位置 ---
def find_whisper():
    candidates = [
        "/usr/local/bin/whisper-cpp",
        "/usr/local/bin/whisper-main",
        "/usr/local/bin/whisper-cli"
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    try:
        res = subprocess.check_output(
            "find /usr/local/Cellar/whisper-cpp -name 'whisper-*' -type f",
            shell=True
        )
        return res.decode().split('\n')[0].strip()
    except:
        return None

whisper_bin = find_whisper()


# ✅ 读取 name.txt

with open("name.txt", "r") as f:
    names = [line.strip() for line in f if line.strip()]

VIDEO_EXTS = [".mp4", ".mov", ".mkv", ".avi"]

def find_video_file(base_name):
    for ext in VIDEO_EXTS:
        candidate = base_name + ext
        if os.path.exists(candidate):
            return candidate
    return None

model_path = os.path.expanduser("~/.cache/whisper-cpp/ggml-small.bin")

def run_command(cmd):
    print(f"执行中: {cmd}")
    subprocess.run(cmd, shell=True, check=True)


if not whisper_bin:
    print("❌ 找不到 whisper-cpp，请检查安装")
    exit()

if not os.path.exists(model_path):
    print(f"❌ 找不到模型文件：{model_path}")
    exit()

for base_name in names:
    input_video = find_video_file(base_name)

    if not input_video:
        print(f"❌ 找不到视频文件: {base_name}")
        continue

    print(f"\n=== 处理中: {base_name} ===")

    output_name = base_name
    temp_audio = f"{output_name}_temp.wav"

    try:
        if not os.path.exists(input_video):
            print(f"❌ 找不到输入文件：{input_video}")
            
        else:
            if os.path.exists(output_name + ".srt"):
                print(f"⏭️ 已存在，跳过: {output_name}")
                continue
            print("--- 步骤 1: 提取音频 ---")
            run_command(f'ffmpeg -y -i "{input_video}" -ar 16000 -ac 1 -c:a pcm_s16le "{temp_audio}"')

            print(f"--- 步骤 2: 使用 {whisper_bin} 转录 ---")
            run_command(
                f'"{whisper_bin}" -m "{model_path}" -f "{temp_audio}" -osrt -of "{output_name}" -l auto'
            )

            print(f"\n🎉 完成！生成文件：{output_name}.srt")

    except Exception as e:
        print(f"\n❌ 运行失败: {e}")
    finally:
        if os.path.exists(temp_audio):
            os.remove(temp_audio)