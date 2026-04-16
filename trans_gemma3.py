import pandas as pd
import ollama
import os

# --- 关键：强制抹除所有代理环境变量，确保只走本地 ---
os.environ["HTTP_PROXY"] = ""
os.environ["HTTPS_PROXY"] = ""
os.environ["ALL_PROXY"] = ""
os.environ["no_proxy"] = "*" 
# ----------------------------------------------

INPUT_FILE = "clips/output.csv"
OUTPUT_FILE = "clips/gemma3_out.csv"
MODEL_NAME = "gemma3:4b"

def translate_with_gemma3(text):
    if pd.isna(text) or not str(text).strip():
        return ""
    
    try:
        # 使用 ollama 官方库，它现在会因为上面的 os.environ 设置而直连
        response = ollama.chat(model=MODEL_NAME, messages=[
            {
                'role': 'user',
                'content': f"Translate to Chinese. Output ONLY translation: {text}",
            },
        ])
        translated = response['message']['content'].strip()
        print(f"✅: {text[:15]}... -> {translated}")
        return translated
    except Exception as e:
        print(f"❌ 翻译出错: {e}")
        return "Error"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"找不到文件: {INPUT_FILE}")
        return

    print(f"读取 CSV 中...")
    df = pd.read_csv(INPUT_FILE)

    print(f"正在启动本地模型 {MODEL_NAME} 进行翻译...")
    df['trans_cn'] = df['text'].apply(translate_with_gemma3)

    # 保存
    df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')
    print(f"\n🎉 搞定！文件已存至: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()