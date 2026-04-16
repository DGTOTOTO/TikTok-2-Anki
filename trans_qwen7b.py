import pandas as pd
import ollama
import os

# 1. 强制屏蔽代理，直连本地 Qwen 7B
os.environ["HTTP_PROXY"] = ""
os.environ["HTTPS_PROXY"] = ""
os.environ["ALL_PROXY"] = ""
os.environ["no_proxy"] = "*" 

# 配置
INPUT_FILE = "clips/output.csv"
OUTPUT_FILE = "clips/qwen7b_out.csv"
MODEL_NAME = "qwen2.5:7b" # 请确保已执行 ollama pull qwen2.5:7b

def translate_with_qwen7b(text):
    """使用 Qwen 7B 进行高质量翻译"""
    if pd.isna(text) or not str(text).strip():
        return ""
    
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[
            {
                'role': 'system', 
                'content': (
                    '你是一位极其专业的英汉同声传译。'
                    '请将输入的英文翻译成地道、自然、符合中国人表达习惯的中文。'
                    '注意：不要机械地翻译单词，要翻译出语境。不要输出任何解释，直接给翻译结果。'
                )
            },
            {
                'role': 'user', 
                'content': text
            },
        ])
        
        translated = response['message']['content'].strip()
        # 简单清理一下可能出现的引导语
        if "翻译：" in translated:
            translated = translated.split("翻译：")[-1]
            
        print(f"Qwen7B: {text[:12]}... -> {translated}")
        return translated
        
    except Exception as e:
        print(f"❌ 运行异常: {e}")
        return "Error"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到文件: {INPUT_FILE}")
        return

    # 读取数据
    df = pd.read_csv(INPUT_FILE)

    print(f"🚀 正在使用 Qwen 7B 翻译 {len(df)} 条数据，这可能需要一点时间...")
    
    # 写入 text_cn 列
    df['text_cn'] = df['text'].apply(translate_with_qwen7b)

    # 保存结果
    df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')
    
    print(f"\n✅ 翻译大功告成！")
    print(f"📄 请检查结果文件: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()