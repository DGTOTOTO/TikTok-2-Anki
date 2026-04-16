import os
import shutil
import glob

def cleanup_workspace():
    # 1. 从 name.txt 读取文件名
    if not os.path.exists('name.txt'):
        print("错误: 找不到 name.txt")
        return

    with open('name.txt', 'r', encoding='utf-8') as f:
        base_name = f.read().strip()

    if not base_name:
        print("提示: name.txt 内容为空，跳过部分清理")
    else:
        # --- 绝对保护名单：防止误删核心资产 ---
        protected_extensions = ('.apkg', '.py', '.txt', '.json', '.csv', '.zip')
        
        # 2. 清理视频文件 (逻辑：匹配 base_name.*，但跳过保护后缀)
        video_pattern = f"{base_name}.*"
        for file in glob.glob(video_pattern):
            # 排除保护后缀和专门处理的 .srt
            if not file.lower().endswith(protected_extensions) and not file.lower().endswith('.srt'):
                try:
                    os.remove(file)
                    print(f"已删除视频文件: {file}")
                except Exception as e:
                    print(f"删除视频失败: {e}")

        # 3. 清理同名 srt 文件
        srt_file = f"{base_name}.srt"
        if os.path.exists(srt_file):
            os.remove(srt_file)
            print(f"已删除字幕文件: {srt_file}")

        # 4. 清理特定的字幕导出文件夹 (同名_Subtitle_Export)
        subtitle_export_dir = f"{base_name}_Subtitle_Export"
        if os.path.exists(subtitle_export_dir) and os.path.isdir(subtitle_export_dir):
            try:
                shutil.rmtree(subtitle_export_dir)
                print(f"已清理文件夹: {subtitle_export_dir}")
            except Exception as e:
                print(f"清理字幕导出文件夹失败: {e}")

    # 5. 清理固定的 clips 文件夹
    if os.path.exists('clips') and os.path.isdir('clips'):
        try:
            shutil.rmtree('clips')
            print("已清理 clips 文件夹")
        except Exception as e:
            print(f"清理 clips 文件夹失败: {e}")

    # 6. 清空 txt 文件内容 (保留文件)
    for txt_file in ['name.txt', 'parameter.txt']:
        if os.path.exists(txt_file):
            with open(txt_file, 'w', encoding='utf-8') as f:
                f.truncate(0)
            print(f"已清空文件内容: {txt_file}")

if __name__ == "__main__":
    cleanup_workspace()
    print("--- 清理工作完成 (已保护 .apkg) ---")