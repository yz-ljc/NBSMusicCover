import struct
import math
import os

# ================= 配置区域 =================
INPUT_FILE = "raw.nbs"
OUTPUT_FILE = "output.track"

# Minecraft 音高限制范围
MIN_PITCH = 0.5
MAX_PITCH = 2.0

# 完全按照你提供的 SOUND_MAPPING_121 列表对应的 ID 映射
INSTRUMENT_MAPPING = {
    0: "BLOCK_NOTE_BLOCK_HARP",         # 0 包含了 HARP / PIANO，这里统一输出为 HARP
    1: "BLOCK_NOTE_BLOCK_BASS",
    2: "BLOCK_NOTE_BLOCK_BASEDRUM",
    3: "BLOCK_NOTE_BLOCK_SNARE",
    4: "BLOCK_NOTE_BLOCK_HAT",
    5: "BLOCK_NOTE_BLOCK_GUITAR",
    6: "BLOCK_NOTE_BLOCK_FLUTE",
    7: "BLOCK_NOTE_BLOCK_BELL",
    8: "BLOCK_NOTE_BLOCK_CHIME",
    9: "BLOCK_NOTE_BLOCK_XYLOPHONE",
    10: "BLOCK_NOTE_BLOCK_IRON_XYLOPHONE",
    11: "BLOCK_NOTE_BLOCK_COW_BELL",
    12: "BLOCK_NOTE_BLOCK_DIDGERIDOO",
    13: "BLOCK_NOTE_BLOCK_BIT",
    14: "BLOCK_NOTE_BLOCK_BANJO",
    15: "BLOCK_NOTE_BLOCK_PLING",
    16: "BLOCK_NOTE_BLOCK_COPPER_HARP", # 16 对应 COPPER_HARP
    17: "BLOCK_NOTE_BLOCK_PIGLIN"       # 17 对应 PIGLIN
}

# ================= 核心逻辑类 =================

class Note:
    def __init__(self, tick, layer, instrument, key, pitch_tweak=0):
        self.tick = tick
        self.layer = layer
        self.instrument = instrument
        self.key = key
        self.pitch_tweak = pitch_tweak 

def read_string(f):
    try:
        length_bytes = f.read(4)
        if not length_bytes: return ""
        length = struct.unpack('<I', length_bytes)[0]
        return f.read(length).decode('utf-8', errors='ignore')
    except:
        return ""

def calculate_pitch(key, fine_pitch=0):
    """
    将 NBS 音高转换为 MC 的 Pitch (0.5 - 2.0)
    强行八度折叠：如果超界，自动升/降八度
    """
    semitones = key - 45 + (fine_pitch / 100.0)
    pitch = math.pow(2, semitones / 12.0)

    # 八度折叠
    while pitch < MIN_PITCH:
        pitch *= 2.0
    while pitch > MAX_PITCH:
        pitch /= 2.0
        
    # 防止浮点精度误差
    if pitch < MIN_PITCH: pitch = MIN_PITCH
    if pitch > MAX_PITCH: pitch = MAX_PITCH
        
    return pitch

def parse_nbs(filename):
    notes = []
    header = {"title": "", "author": "", "tempo": 10.0}
    
    if not os.path.exists(filename):
        return None, None

    with open(filename, 'rb') as f:
        first_short = struct.unpack('<H', f.read(2))[0]
        version = 0
        if first_short == 0:
            version = struct.unpack('B', f.read(1))[0]
            f.read(1) # vanilla_inst_count
            f.read(2) # length
        else:
            version = 0 
        
        # 跳过 Layer count
        struct.unpack('<H', f.read(2)) 
        
        header["title"] = read_string(f)
        header["author"] = read_string(f)
        read_string(f) 
        read_string(f) 
        
        tempo_int = struct.unpack('<H', f.read(2))[0]
        header["tempo"] = tempo_int / 100.0 # 解析为带小数的TPS
        
        f.read(23) 
        read_string(f) 
        if version >= 4: f.read(4) 

        current_tick = -1
        while True:
            jump_bytes = f.read(2)
            if not jump_bytes: break
            tick_jump = struct.unpack('<H', jump_bytes)[0]
            if tick_jump == 0: break 
            
            current_tick += tick_jump
            
            while True:
                layer_jump_bytes = f.read(2)
                if not layer_jump_bytes: break
                layer_jump = struct.unpack('<H', layer_jump_bytes)[0]
                if layer_jump == 0: break
                
                inst = struct.unpack('B', f.read(1))[0]
                key = struct.unpack('B', f.read(1))[0]
                
                fine_pitch = 0
                if version >= 4:
                    f.read(1); f.read(1) # vel, pan
                    fine_pitch = struct.unpack('<h', f.read(2))[0]
                
                notes.append(Note(current_tick, 0, inst, key, fine_pitch))

    return header, notes

def generate_track_file(header, notes, outfile):
    notes.sort(key=lambda x: x.tick)
    tick_map = {}
    for n in notes:
        if n.tick not in tick_map: tick_map[n.tick] = []
        tick_map[n.tick].append(n)
    
    sorted_ticks = sorted(tick_map.keys())
    
    with open(outfile, 'w', encoding='utf-8') as f:
        author = header['author'].replace('\n', '').strip() or "Unknown"
        title = header['title'].replace('\n', '').strip() or "Unknown"
        
        f.write(f"#AU = {author}\n")
        f.write(f"#TITLE = {title}\n")
        f.write(f"@{header['tempo']}\n") # 写入换算后的 TPS
        
        last_tick = 0
        
        for tick in sorted_ticks:
            wait_ticks = tick - last_tick
            if wait_ticks > 0:
                f.write(f"r {wait_ticks}\n")
            
            for n in tick_map[tick]:
                # 严格按照你提供的列表，超出列表范围的暂且回落到 0 (HARP)
                inst_name = INSTRUMENT_MAPPING.get(n.instrument, "BLOCK_NOTE_BLOCK_HARP")
                final_pitch = calculate_pitch(n.key, n.pitch_tweak)
                
                f.write(f"p Sound.{inst_name} {final_pitch:.6f}f\n")
            
            last_tick = tick
            
    print(f"✅ .track 文件生成成功！")
    print(f"📂 输出位置: {OUTPUT_FILE}")

if __name__ == "__main__":
    header_info, note_data = parse_nbs(INPUT_FILE)
    if header_info and note_data:
        generate_track_file(header_info, note_data, OUTPUT_FILE)
    else:
        print("❌ 解析失败，请检查 NBS 文件。")