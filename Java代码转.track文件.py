import re
import os

def convert_music_format():
    input_filename = 'javamusic.txt'
    output_filename = 'mymusic.txt'

    if not os.path.exists(input_filename):
        print(f"错误: 找不到文件 '{input_filename}'。")
        print("请创建一个名为 javamusic.txt 的文件，并将你的Java代码粘贴进去。")
        return

    print(f"正在读取 {input_filename} ...")

    converted_lines = []

    regex_rt = re.compile(r'CalculateTick\.rT\((.*?)\);')
    regex_pt = re.compile(r'playTone\((.*?),\s*(.*?)\);')
    regex_actionbar = re.compile(r'sendActionBar\((.*?)\);')

    try:
        with open(input_filename, 'r', encoding='utf-8') as f_in:
            for line in f_in:
                line = line.strip()
                if not line:
                    continue

                # 1. 延迟
                match_rt = regex_rt.search(line)
                if match_rt:
                    ticks = match_rt.group(1)
                    converted_lines.append(f"r {ticks}")
                    continue

                # 2. ��效
                match_pt = regex_pt.search(line)
                if match_pt:
                    sound = match_pt.group(1)
                    pitch = match_pt.group(2)
                    converted_lines.append(f"p {sound} {pitch}")
                    continue

                # 3. 消息栏 sendActionBar - 前面加 c
                match_ab = regex_actionbar.search(line)
                if match_ab:
                    content = match_ab.group(1)
                    str_matches = re.findall(r'"([^"]*)"', content)
                    final_message = ''.join(str_matches).strip()
                    if final_message:
                        converted_lines.append(f"c {final_message}")
                    continue

        with open(output_filename, 'w', encoding='utf-8') as f_out:
            f_out.write("\n".join(converted_lines))

        print(f"转换成功！已生成文件: {output_filename}")
        print(f"共转换了 {len(converted_lines)} 行指令。")

    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == "__main__":
    convert_music_format()