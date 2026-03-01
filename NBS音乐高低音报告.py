import struct
import math
import os

INPUT_FILE = "test.nbs"      # 输入文件名
OUTPUT_FILE = "nbs.txt"      # 输出文件名
PITCH_LIMIT_REPORT = "pitch_limit_report.txt" # 音高超限报告文件

MIN_PLAYABLE_PITCH = 0.5 # Minecraft playTone 安全下限 (F#3)
MAX_PLAYABLE_PITCH = 2.0 # Minecraft playTone 安全上限 (F#5)

# NBS 内置乐器 ID 映射 (0-18)
# ... (保持不变)
INSTRUMENT_NAMES = {
    0: "BLOCK_NOTE_BLOCK_HARP",        # Piano
    1: "BLOCK_NOTE_BLOCK_BASS",        # Double Bass
    2: "BLOCK_NOTE_BLOCK_BASEDRUM",    # Bass Drum
    3: "BLOCK_NOTE_BLOCK_SNARE",       # Snare Drum
    4: "BLOCK_NOTE_BLOCK_HAT",         # Click
    5: "BLOCK_NOTE_BLOCK_GUITAR",      # Guitar
    6: "BLOCK_NOTE_BLOCK_FLUTE",       # Flute
    7: "BLOCK_NOTE_BLOCK_BELL",        # Bell
    8: "BLOCK_NOTE_BLOCK_CHIME",       # Chime
    9: "BLOCK_NOTE_BLOCK_XYLOPHONE",   # Xylophone
    10: "BLOCK_NOTE_BLOCK_IRON_XYLOPHONE", # Iron Xylophone
    11: "BLOCK_NOTE_BLOCK_COW_BELL",   # Cow Bell
    12: "BLOCK_NOTE_BLOCK_DIDGERIDOO", # Didgeridoo
    13: "BLOCK_NOTE_BLOCK_BIT",        # Bit
    14: "BLOCK_NOTE_BLOCK_BANJO",      # Banjo
    15: "BLOCK_NOTE_BLOCK_PLING",      # Pling
    16: "BLOCK_NOTE_BLOCK_COPPER_HARP", # Since 1.21? (NBS V5 support)
    17: "BLOCK_NOTE_BLOCK_PIGLIN",     # Since 1.21?
}

class Note:
    # ... (保持不变)
    def __init__(self, tick, layer, instrument, key, velocity, pan, pitch):
        self.tick = tick
        self.layer = layer
        self.instrument = instrument
        self.key = key
        self.velocity = velocity
        self.pan = pan
        self.pitch = pitch # Fine pitch correction (cents)

def read_string(f):
    # ... (保持不变)
    """读取 NBS 格式的 Pascal String (Int Length + Bytes)"""
    try:
        length_bytes = f.read(4)
        if not length_bytes: return ""
        length = struct.unpack('<I', length_bytes)[0]
        return f.read(length).decode('utf-8', errors='ignore')
    except:
        return ""

def nbs_key_to_float_pitch(key, fine_pitch_cents=0):
    # ... (保持不变)
    """
    将 NBS Key 转换为 Minecraft playTone 的 pitch 值。
    NBS 标准：Key 45 = F#4 (Pitch 1.0)
    公式：2 ^ ((Key - 45 + cents/100) / 12)
    """
    semitones = key - 45 + (fine_pitch_cents / 100.0)
    return math.pow(2, semitones / 12.0)

# parse_nbs 和 generate_script 函数保持不变，因为它们只负责读写数据格式
# =========================================================================
# (parse_nbs 和 generate_script 的代码保持原样，省略以保持简洁)
def parse_nbs(filename):
    notes = []
    custom_instruments = {} # ID -> Name
    
    if not os.path.exists(filename):
        print(f"❌ 找不到文件: {filename}")
        return [], {}

    with open(filename, 'rb') as f:
        # 1. Header 解析
        # NBS V1-V5: 前两个字节为 0 表示是新版本格式
        first_short = struct.unpack('<H', f.read(2))[0]
        
        version = 0
        if first_short == 0:
            version = struct.unpack('B', f.read(1))[0] # Version byte
            vanilla_inst_count = struct.unpack('B', f.read(1))[0] # usually 16 or 18
        else:
            # 旧版本兼容 (Version 0) - 这里主要针对 V5，不做旧版详细兼容
            version = 0 
            vanilla_inst_count = 16
            f.seek(0) # reset
            
        if version >= 3:
            song_length = struct.unpack('<H', f.read(2))[0]
        else:
            song_length = first_short # 旧版逻辑

        # 读取 Header 剩余部分以正确定位到 Note Block
        # Layer height (H)
        total_layers = struct.unpack('<H', f.read(2))[0]
        
        # Metadata
        read_string(f) # Song name
        read_string(f) # Author
        read_string(f) # Original author
        read_string(f) # Description
        
        struct.unpack('<H', f.read(2))[0] # Tempo
        
        # 跳过 Auto-save (1), Time sig (1), Minutes (4), Clicks (4+4), Added/Removed (4+4), MIDI name (S)
        f.read(23) 
        read_string(f) # Import filename
        
        if version >= 4:
            f.read(1) # Loop on/off
            f.read(1) # Max loop count
            f.read(2) # Loop start tick
        
        # 2. Note Blocks 解析 (核心部分)
        current_tick = -1
        
        while True:
            # 读取 Tick Jump
            jump_bytes = f.read(2)
            if not jump_bytes: break
            tick_jump = struct.unpack('<H', jump_bytes)[0]
            
            if tick_jump == 0:
                # Tick Jump 为 0 表示 Note 部分结束
                break
                
            current_tick += tick_jump
            current_layer = -1
            
            while True:
                # 读取 Layer Jump
                layer_jump_bytes = f.read(2)
                if not layer_jump_bytes: break
                layer_jump = struct.unpack('<H', layer_jump_bytes)[0]
                
                if layer_jump == 0:
                    # Layer Jump 为 0 表示当前 Tick 结束，进入下一个 Tick
                    break
                    
                current_layer += layer_jump
                
                # 读取 Instrument 和 Key
                inst = struct.unpack('B', f.read(1))[0]
                key = struct.unpack('B', f.read(1))[0]
                
                vel = 100
                pan = 100
                pitch = 0
                
                # V4+ 包含额外属性
                if version >= 4:
                    vel = struct.unpack('B', f.read(1))[0]
                    pan = struct.unpack('B', f.read(1))[0]
                    pitch = struct.unpack('<h', f.read(2))[0] # Signed Short (Fine pitch)
                
                notes.append(Note(current_tick, current_layer, inst, key, vel, pan, pitch))

        # 3. 解析 Layer Info 和 自定义乐器
        # 我们需要读过 Layer Info 才能拿到 Custom Instruments
        # 数据在 Note Block 结束符 (00 00) 之后
        
        # Layer Info
        for _ in range(total_layers):
            read_string(f) # Name
            if version >= 4: f.read(1) # Lock
            f.read(1) # Volume
            if version >= 2: f.read(1) # Stereo
            
        # Custom Instruments
        try:
            custom_count_byte = f.read(1)
            if custom_count_byte:
                custom_count = struct.unpack('B', custom_count_byte)[0]
                for i in range(custom_count):
                    name = read_string(f)
                    filename_str = read_string(f)
                    f.read(1) # key
                    f.read(1) # press key
                    
                    # 映射 ID
                    real_id = vanilla_inst_count + i
                    custom_instruments[real_id] = name
        except:
            pass
            
    return notes, custom_instruments

def generate_script(notes, custom_map, outfile):
    # This function is not used in the detection mode, 
    # but kept here for completeness and future use.
    notes.sort(key=lambda x: (x.tick, x.layer))
    
    with open(outfile, 'w', encoding='utf-8') as f:
        last_tick = 0
        
        # 将音符按 tick 分组
        tick_map = {}
        for n in notes:
            if n.tick not in tick_map: tick_map[n.tick] = []
            tick_map[n.tick].append(n)
            
        sorted_ticks = sorted(tick_map.keys())
        
        for tick in sorted_ticks:
            # 1. 计算等待时间 (rTBloom)
            wait = tick - last_tick
            if wait > 0:
                # 根据你的示例，如果有多个空 tick，可能是累加或者单次调用
                # 这里生成标准的等待逻辑
                f.write(f"                CalculateTick.rT({wait});\n")
            
            # 2. 播放当前 Tick 的所有音符
            for n in tick_map[tick]:
                inst_name = "UNKNOWN"
                
                # 获取乐器名
                if n.instrument in custom_map:
                    # 自定义乐器
                    inst_name = custom_map[n.instrument]
                    # 如果读取到的名字是 "Sound.XYZ"，去掉前缀，因为下面会加
                    if inst_name.startswith("Sound."):
                        inst_name = inst_name.replace("Sound.", "")
                elif n.instrument in INSTRUMENT_NAMES:
                    # 原版乐器
                    inst_name = INSTRUMENT_NAMES[n.instrument]
                else:
                    inst_name = f"BLOCK_NOTE_BLOCK_HARP" # 默认兜底
                
                # 计算音高
                pitch_val = nbs_key_to_float_pitch(n.key, n.pitch)
                
                # 写入代码
                f.write(f"                playTone(Sound.{inst_name}, {pitch_val:.6f}f);\n")
            
            last_tick = tick
# =========================================================================

if __name__ == "__main__":
    print(f"📂 开始解析 {INPUT_FILE} (V5 模式)...")
    
    notes, custom_inst = parse_nbs(INPUT_FILE)
    
    if len(notes) == 0:
        print("\n⚠️ 未读取到任何音符，请检查文件是否损坏。")
    else:
        out_of_range_notes = []
        
        # 遍历所有音符进行检测
        for n in notes:
            pitch_val = nbs_key_to_float_pitch(n.key, n.pitch)
            
            # 检查是否超出播放范围 ( < 0.5 或 > 2.0 )
            if pitch_val < MIN_PLAYABLE_PITCH or pitch_val > MAX_PLAYABLE_PITCH:
                
                original_inst = custom_inst.get(n.instrument) or INSTRUMENT_NAMES.get(n.instrument, f"ID:{n.instrument}")
                
                shifts = 0
                target_pitch = pitch_val
                direction = ""

                if pitch_val > MAX_PLAYABLE_PITCH:
                    # 处理超高音：向下偏移八度
                    direction = "高音-下移"
                    while target_pitch > MAX_PLAYABLE_PITCH:
                        target_pitch /= 2.0
                        shifts += 1
                elif pitch_val < MIN_PLAYABLE_PITCH:
                    # 处理超低音：向上偏移八度
                    direction = "低音-上移"
                    while target_pitch < MIN_PLAYABLE_PITCH:
                        target_pitch *= 2.0
                        shifts += 1

                out_of_range_notes.append({
                    "tick": n.tick,
                    "key": n.key,
                    "original_instrument": original_inst,
                    "original_pitch": pitch_val,
                    "target_pitch": target_pitch,
                    "octave_shifts": shifts,
                    "direction": direction
                })
        
        print("\n=====================================================================")
        print(f"🎹 音高超限检测报告 ({INPUT_FILE})")
        print(f"安全范围: {MIN_PLAYABLE_PITCH} (F#3) 到 {MAX_PLAYABLE_PITCH} (F#5)")
        print("=====================================================================")
        
        if len(out_of_range_notes) == 0:
            print(f"🎉 文件中所有音符都在安全播放范围内。所有音符都可以正常播放！")
        else:
            print(f"❌ 警告：检测到 {len(out_of_range_notes)} 个音符超出安全播放范围。")
            print(f"👉 详情已导出到 {PITCH_LIMIT_REPORT}，请根据 '偏移八度数' 确定替代乐器。")

            with open(PITCH_LIMIT_REPORT, 'w', encoding='utf-8') as f:
                f.write(f"音高超限检测报告: {INPUT_FILE}\n")
                f.write(f"Minecraft PlayTone 安全范围: {MIN_PLAYABLE_PITCH} 到 {MAX_PLAYABLE_PITCH}\n\n")
                f.write("{:<6} | {:<12} | {:<4} | {:<20} | {:<15} | {:<15} | {:<15}\n".format(
                    "Tick", "方向", "Key", "原乐器", "原 Pitch", "目标 Pitch", "偏移八度数"
                ))
                f.write("-" * 90 + "\n")

                for note_info in out_of_range_notes:
                    line = "{:<6} | {:<12} | {:<4} | {:<20} | {:<15.6f} | {:<15.6f} | {:<15}\n".format(
                        note_info["tick"],
                        note_info["direction"],
                        note_info["key"],
                        note_info["original_instrument"],
                        note_info["original_pitch"],
                        note_info["target_pitch"],
                        note_info["octave_shifts"]
                    )
                    print(line.strip()) # 打印到控制台
                    f.write(line) # 写入文件
            
            print("\n请检查报告文件，然后告诉我你希望如何替换这些超限音符（例如：'所有低音-上移1个八度的音符都用 BLOCK_NOTE_BLOCK_BASS 替换'）。")