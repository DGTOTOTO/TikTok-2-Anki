import subprocess
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def check_clash():
    print(" 环境预检 ".center(64, "!"))
    print("-" * 64)
    choice = input("🌍  是否已关闭 Clash Global？(防止翻译 API 连接失败) [y/n]: ").strip().lower()
    if choice != 'y':
        print("\n🛑 脚本已安全退出。请在 Rule 模式或关闭代理后重试。")
        sys.exit(0)
    print("✅ 环境检查通过。")
    print("-" * 64)

def input_series_number():
    print(" 序号设置 ".center(64, "="))
    series_num = input("📝 请输入卡片序号 (如 07, 08 等): ").strip()
    if not series_num:
        print("⚠️  未输入序号，将使用默认方式（不添加前缀）")
        print("-" * 64)
        return None
    
    # 读取现有的 parameter.txt 内容（保留打码参数）
    param_path = BASE_DIR / "parameter.txt"
    existing_content = ""
    if param_path.exists():
        with open(param_path, "r", encoding="utf-8") as f:
            existing_content = f.read()
    
    # 写入时保留现有内容并添加序号
    try:
        with open(param_path, "w", encoding="utf-8") as f:
            # 先写入现有的打码参数（去掉旧的序号）
            for line in existing_content.split("\n"):
                line = line.strip()
                if line and not line.startswith("series-number="):
                    f.write(line + "\n")
            # 再写入新的序号
            f.write(f"series-number={series_num}\n")
        print(f"✅ 序号已保存: {series_num}")
    except Exception as e:
        print(f"⚠️  无法写入 parameter.txt: {e}")
    print("-" * 64)
    return series_num

def print_banner(emoji, title):
    print(f" {emoji}  {title} ".center(64, " "))
    print("-" * 64)

def confirm_cleanup():
    print(" 清理前确认 ".center(64, "!"))
    print("-" * 64)
    choice = input("⚠️  即将清理工作区文件。是否继续？(此操作不可撤销) [y/n]: ").strip().lower()
    if choice != 'y':
        print("\n🛑 清理已取消。")
        sys.exit(0)
    print("✅ 确认无误，开始清理。")
    print("-" * 64)

def run_command(command):
    try:
        subprocess.run(command, shell=True, check=True)
        return True
    except subprocess.CalledProcessError:
        print(f"\n🛑 [STOP] 工作流已停下。")
        return False

def main():
    check_clash()
    input_series_number()
    
    py_exec = sys.executable
    print_banner("🎧", "STARTING WORKFLOW B: CARD GENERATION")

    # 核心脚本路径定义 (全部确保为下划线)
    scripts = {
        "listen": BASE_DIR / "go_listen.py",
        "qwen":   BASE_DIR / "trans_qwen7b.py",
        "speak":  BASE_DIR / "go_speak.py",
        "clear":  BASE_DIR / "clear.py",
        "safety": BASE_DIR / "make_safe.py",
    }

    # 7. Listen Cards
    print_banner("✂️", "STEP 1: go_listen.py")
    if not run_command(f"'{py_exec}' '{scripts['listen']}'"): return

    # 8 & 9. Qwen Translation
    print_banner("🤖", "STEP 2: trans_qwen7b.py")
    venv_python = os.path.expanduser("~/translator-env/bin/python")
    
    if os.path.exists(venv_python):
        cmd_trans = f"'{venv_python}' '{scripts['qwen']}'"
    else:
        cmd_trans = f"'{py_exec}' '{scripts['qwen']}'"
        
    if not run_command(cmd_trans): return

    # 10. Speak Cards
    print_banner("🗣️", "STEP 3: go_speak.py")
    if not run_command(f"'{py_exec}' '{scripts['speak']}'"): return

    # 11. Safety Index Card
    print_banner("🛡️", "STEP 4: make_safe.py")
    if os.path.exists(venv_python):
        cmd_safety = f"'{venv_python}' '{scripts['safety']}'"
    else:
        cmd_safety = f"'{py_exec}' '{scripts['safety']}'"

    if not run_command(cmd_safety): return

    # 12. Cleanup
    confirm_cleanup()
    print_banner("🧹", "STEP 5: clear.py")
    if not run_command(f"'{py_exec}' '{scripts['clear']}'"): return

    print("✨" * 32)
    print("🎊  ALL DONE!  🎊")
    print("✨" * 32)

if __name__ == "__main__":
    main()