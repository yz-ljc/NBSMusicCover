import struct

def read_string(f):
    length_bytes = f.read(4)
    if not length_bytes or len(length_bytes) < 4:
        return ""
    (length,) = struct.unpack('<I', length_bytes)
    return f.read(length).decode('utf-8')

def parse_nbs(filename):
    with open(filename, 'rb') as f:
        # 跳过头部
        f.read(2)  # Song length (old, always 0 for V5+)
        version = struct.unpack('B', f.read(1))[0]
        vanilla_count = struct.unpack('B', f.read(1))[0]
        song_length = struct.unpack('<H', f.read(2))[0]
        total_layers = struct.unpack('<H', f.read(2))[0]
        # 跳过元数据
        for _ in range(4): read_string(f)
        f.read(2 + 1 + 1 + 1)
        for _ in range(5): f.read(4)
        read_string(f)
        f.read(1 + 1 + 2)
        # 解码所有音符事件
        notes = []  # (tick, layer, instrument, key, velocity, pan, pitch)
        tick = -1
        while True:
            tick_jump_bytes = f.read(2)
            if not tick_jump_bytes or len(tick_jump_bytes) < 2:
                break
            tick_jump = struct.unpack('<H', tick_jump_bytes)[0]
            if tick_jump == 0: break
            tick += tick_jump
            layer = -1
            while True:
                layer_jump_bytes = f.read(2)
                if not layer_jump_bytes or len(layer_jump_bytes) < 2:
                    break
                layer_jump = struct.unpack('<H', layer_jump_bytes)[0]
                if layer_jump == 0: break
                layer += layer_jump
                inst = struct.unpack('B', f.read(1))[0]
                key = struct.unpack('B', f.read(1))[0]
                velocity = struct.unpack('B', f.read(1))[0]
                pan = struct.unpack('B', f.read(1))[0]
                pitch = struct.unpack('<h', f.read(2))[0]
                notes.append((tick, layer, inst, key, velocity, pan, pitch))
        return notes

if __name__ == "__main__":
    nbs_file = "test.nbs"
    out_file = "originalnbs.txt"
    notes = parse_nbs(nbs_file)
    with open(out_file, 'w', encoding='utf-8') as f:
        for note in notes:
            tick, layer, inst, key, velocity, pan, pitch = note
            f.write(f"tick={tick}, layer={layer}, instrument={inst}, key={key}, velocity={velocity}, pan={pan}, pitch={pitch}\n")
    print(f"✅ 已输出所有原始事件到 {out_file}，共{len(notes)}个音符。")