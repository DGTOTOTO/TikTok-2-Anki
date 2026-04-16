import subprocess
import sys
import os
from pathlib import Path

# 获取真实的物理路径，修正 macOS 的大小写偏差
BASE_DIR = Path(__file__).resolve().parent

def print_banner(emoji, title):
    print(f" {emoji}  {title} ".center(64, " "))
    print("-" * 64)

def run_command(command):
    try:
        subprocess.run(command, shell=True, check=True)
        return True
    except subprocess.CalledProcessError:
        print(f"\n❌ [ERROR] 执行中断，请检查上方日志。")
        return False

def main():
    py_exec = sys.executable
    print_banner("🚀", "PRE-PROCESSING START")

    # 1. 参数处理
    mask_params = " ".join(sys.argv[1:])
    if not mask_params:
        mask_params = input("📝 请输入打码参数 (格式: --mask-left 5% --mask-top 75% --mask-width 90% --mask-height 15%): ")
    
    # 解析命令行参数格式 (--mask-left 5% --mask-top 75% ...) 为 parameter.txt 格式
    mask_config = {}
    parts = mask_params.split()
    i = 0
    while i < len(parts):
        if parts[i].startswith("--mask-"):
            key = parts[i][2:]  # 去掉 --
            if i + 1 < len(parts) and not parts[i + 1].startswith("--"):
                value = parts[i + 1]
                mask_config[key] = value
                i += 2
            else:
                i += 1
        else:
            i += 1
    
    # 写入 parameter.txt（使用 key=value 格式）
    param_path = BASE_DIR / "parameter.txt"
    with open(param_path, "w", encoding="utf-8") as f:
        for key, value in mask_config.items():
            f.write(f"{key}={value}\n")
    
    if mask_config:
        print("✅ 已保存打码参数:")
        for key, value in mask_config.items():
            print(f"   {key}={value}")
    else:
        print("⚠️  未识别到有效参数")

    # 2. 执行 rename.py
    rename_py = BASE_DIR / "rename.py"
    print_banner("🏷️", "STEP 1: rename.py")
    if not run_command(f"'{py_exec}' '{rename_py}'"): return

    # 3. 执行 go_whisper.py (修正为下划线)
    whisper_py = BASE_DIR / "go_whisper.py"
    print_banner("🎙️", "STEP 2: go_whisper.py")
    if not run_command(f"'{py_exec}' '{whisper_py}'"): return

    print("-" * 64)
    print("✨ STAGE A DONE | 请进入 ArcTime Pro 手动精校")
    print("-" * 64)

if __name__ == "__main__":
    main()