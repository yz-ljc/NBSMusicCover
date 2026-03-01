import re
import os

# ================= 配置区 =================
INPUT_FILE = "input.txt"      # 你的原版日志输入文件
OUTPUT_FILE = "output.track"  # 转换后的输出文件

# .track 文件的头部信息
TRACK_AU = "YZ_Ljc_ 爬谱"
TRACK_TITLE = "Skyblock - Winter"
TRACK_COLOR = "E8B6F5"
TRACK_SPEED = "@40.0"

# 预设的 Java 1.21.4+ Sound 映射表
SOUND_MAPPINGS = {
    "block.note_block.bass": "Sound.BLOCK_NOTE_BLOCK_BASS",
    "block.note_block.harp": "Sound.BLOCK_NOTE_BLOCK_HARP",
    "block.note_block.chime": "Sound.BLOCK_NOTE_BLOCK_CHIME",
    "block.note_block.bell": "Sound.BLOCK_NOTE_BLOCK_BELL",
    "block.note_block.flute": "Sound.BLOCK_NOTE_BLOCK_FLUTE",
    "block.note_block.snare": "Sound.BLOCK_NOTE_BLOCK_SNARE",
    "block.note_block.hat": "Sound.BLOCK_NOTE_BLOCK_HAT",
    "block.note_block.basedrum": "Sound.BLOCK_NOTE_BLOCK_BASEDRUM",
    "block.note_block.guitar": "Sound.BLOCK_NOTE_BLOCK_GUITAR",
    "block.note_block.xylophone": "Sound.BLOCK_NOTE_BLOCK_XYLOPHONE",
    "block.note_block.iron_xylophone": "Sound.BLOCK_NOTE_BLOCK_IRON_XYLOPHONE",
    "block.note_block.cow_bell": "Sound.BLOCK_NOTE_BLOCK_COW_BELL",
    "block.note_block.didgeridoo": "Sound.BLOCK_NOTE_BLOCK_DIDGERIDOO",
    "block.note_block.bit": "Sound.BLOCK_NOTE_BLOCK_BIT",
    "block.note_block.banjo": "Sound.BLOCK_NOTE_BLOCK_BANJO",
    "block.note_block.pling": "Sound.BLOCK_NOTE_BLOCK_PLING",
    "entity.experience_orb.pickup": "Sound.ENTITY_EXPERIENCE_ORB_PICKUP",
    "entity.silverfish.hurt": "Sound.ENTITY_SILVERFISH_HURT",
    "block.lava.extinguish": "Sound.BLOCK_LAVA_EXTINGUISH",
    "block.glass.break": "Sound.BLOCK_GLASS_BREAK",
    "entity.generic.explode": "Sound.ENTITY_GENERIC_EXPLODE",
    "block.anvil.land": "Sound.BLOCK_ANVIL_LAND",
}

# 过滤列表：填入你不想解析的音效原名（例如不需要环境音或者某种特定的乐器）
IGNORE_SOUNDS = {
    "entity.player.step",    # 示例：忽略玩家脚步声
}
# ==========================================

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"找不到输入文件 {INPUT_FILE}，请先创建并粘贴你的日志内容！")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # 正则表达式匹配日志
    pattern = re.compile(r"Time:\s*(\d+)\s*\->\s*PlaySoundEvent\(soundName='([^']+)',\s*pitch=([\d\.]+),\s*volume=([\d\.]+)")
    
    events = []
    ignored_count = 0

    for match in pattern.finditer(content):
        tick_time = int(match.group(1))
        sound_name = match.group(2)
        
        # 如果该音效在过滤列表中，直接跳过
        if sound_name in IGNORE_SOUNDS:
            ignored_count += 1
            continue

        pitch = float(match.group(3))
        volume = float(match.group(4))
        events.append({
            "time": tick_time,
            "sound": sound_name,
            "pitch": pitch,
            "volume": volume
        })

    if not events:
        print("没有在输入文件中找到任何符合格式且未被过滤的音效事件！")
        return

    # 按时间排序，确保休止符(r)计算正确
    events.sort(key=lambda x: x["time"])

    output_lines = [
        f"#AU = {TRACK_AU}",
        f"#TITLE = {TRACK_TITLE}",
        f"#COLOR = {TRACK_COLOR}",
        TRACK_SPEED
    ]

    current_time = events[0]["time"]
    unknown_sounds = set()

    for event in events:
        t = event["time"]
        snd = event["sound"]
        p = event["pitch"]
        v = event["volume"]

        # 处理时间差（r）
        if t > current_time:
            delta = t - current_time
            output_lines.append(f"r {delta}")
            current_time = t

        # 处理声音枚举名
        if snd in SOUND_MAPPINGS:
            mapped_snd = SOUND_MAPPINGS[snd]
        else:
            mapped_snd = snd
            unknown_sounds.add(snd)

        # 格式化音量（如果是 1.0 就显示为 1，如果是 0.2 就显示为 0.2）
        formatted_vol = f"{v:g}"

        # 格式化输出：p <Sound> <pitch>f <volume>
        output_lines.append(f"p {mapped_snd} {p}f {formatted_vol}")

    # 写入文件
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines) + "\n")

    print(f"✅ 转换完成！共转换了 {len(events)} 个音符，过滤了 {ignored_count} 个音效。已保存到 {OUTPUT_FILE}")

    # 报告未收录的音效
    if unknown_sounds:
        print("\n⚠️ 警告：以下音效不在预设映射表中，已原样输出，请在 track 文件中手动一键替换：")
        for us in unknown_sounds:
            print(f" - {us}")
    else:
        print("\n🎉 完美！所有转换的音效都在预设映射表中找到了对应的 Java 命名。")

if __name__ == "__main__":
    main()