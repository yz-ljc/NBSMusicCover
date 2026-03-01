import requests
import time
import json
import os

API_ENDPOINT = "https://api.noteblock.world/v1/song"
KEYWORDS = [
    "badapple", "bad apple"
]
OUTPUT_FILE = "result.rxt"
PAGE_SIZE = 100

def contains_keyword_in_title(item, keywords):
    title = item.get("title", "").lower()
    return any(kw in title for kw in keywords)

def search_and_save():
    abs_output = os.path.abspath(OUTPUT_FILE)
    page = 1
    found = 0
    print(f"本次结果将写入文件: {abs_output}\n")
    with open(abs_output, "w", encoding="utf-8") as f:
        while True:
            try:
                print(f"请求第 {page} 页...")
                params = {
                    "page": page,
                    "limit": PAGE_SIZE
                }
                resp = requests.get(API_ENDPOINT, params=params, timeout=10)
                print("发送的请求URL:", resp.url)
                
                if resp.status_code != 200:
                    print(f"请求失败: {resp.status_code}，结束。")
                    break
                
                data = resp.json()
                
                # --- 修改重点开始 ---
                # API 返回的是 {"content": [...], ...} 结构
                # 所以要从 data["content"] 里取列表
                songs = data.get("content", [])
                
                if not isinstance(songs, list):
                    print("API返回结构中 content 不是列表，终止。")
                    print("返回数据预览:", json.dumps(data)[:100]) # 打印一点看看
                    break
                
                if not songs:
                    print("本页 content 为空（已无更多数据），结束。")
                    break
                # --- 修改重点结束 ---

                for item in songs:
                    if contains_keyword_in_title(item, KEYWORDS):
                        f.write(json.dumps(item, ensure_ascii=False) + "\n")
                        f.flush()  # 实时写磁盘
                        print(f"找到: {item.get('title')} (id: {item.get('publicId')})")
                        found += 1
                
                print(f"本页查找完成，累计找到 {found} 条，等待下页……")
                page += 1
                time.sleep(1.5)
            except KeyboardInterrupt:
                print("检测到手动停止，退出。")
                break
            except Exception as e:
                print(f"出现异常: {e}，跳过本页。")
                page += 1
                time.sleep(2)

    print(f"\n全部完成，累计写入 {found} 条符合条件的数据到 {abs_output}")

if __name__ == "__main__":
    search_and_save()