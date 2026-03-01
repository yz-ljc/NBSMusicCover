import struct
import os

INPUT_FILE = "raw.nbs"
DUMP_FILE = "nbs_raw_dump.txt"

class NBSParser:
    def __init__(self, filename):
        self.filename = filename
        self.f = open(filename, 'rb')
        self.version = 0
        
    def read_byte(self):
        return struct.unpack('B', self.f.read(1))[0]

    def read_short(self):
        return struct.unpack('<H', self.f.read(2))[0]
    
    def read_signed_short(self):
        return struct.unpack('<h', self.f.read(2))[0]

    def read_int(self):
        return struct.unpack('<I', self.f.read(4))[0]

    def read_string(self):
        length = self.read_int()
        if length == 0: return ""
        return self.f.read(length).decode('utf-8', errors='replace')

    def parse(self, out_file):
        with open(out_file, 'w', encoding='utf-8') as out:
            def log(text):
                print(text)
                out.write(text + "\n")

            log(f"========== 开始解包: {self.filename} ==========")
            
            # --- 1. Header (文件头) ---
            log("\n[1. 文件头信息 Header]")
            first_short = self.read_short()
            if first_short == 0:
                self.version = self.read_byte()
                vanilla_inst_count = self.read_byte()
                if self.version >= 3:
                    song_length = self.read_short()
                else:
                    song_length = "N/A"
            else:
                self.version = 0 # Classic version
                song_length = first_short
                vanilla_inst_count = 16

            layer_count = self.read_short()
            title = self.read_string()
            author = self.read_string()
            original_author = self.read_string()
            description = self.read_string()
            tempo = self.read_short() / 100.0
            
            auto_save = self.read_byte()
            auto_save_duration = self.read_byte()
            time_signature = self.read_byte()
            minutes_spent = self.read_int()
            left_clicks = self.read_int()
            right_clicks = self.read_int()
            blocks_added = self.read_int()
            blocks_removed = self.read_int()
            midi_file_name = self.read_string()
            
            loop_on = False
            max_loop_count = 0
            loop_start_tick = 0
            if self.version >= 4:
                loop_on = self.read_byte() == 1
                max_loop_count = self.read_byte()
                loop_start_tick = self.read_short()

            log(f"NBS 版本: {self.version} (0为经典版)")
            log(f"原版乐器数量: {vanilla_inst_count}")
            log(f"歌曲长度(Ticks): {song_length}")
            log(f"层数 (Layer Count): {layer_count}")
            log(f"歌名: {title}")
            log(f"作者: {author}")
            log(f"原作者: {original_author}")
            log(f"描述: {description}")
            log(f"速度 (Tempo): {tempo} t/s")
            log(f"拍号 (Time Signature): {time_signature}/4")
            log(f"循环开启 (v4+): {loop_on} | 最大循环次数: {max_loop_count} | 循环起点Tick: {loop_start_tick}")

            # --- 2. Notes (音符数据) ---
            log("\n[2. 音符数据 Notes]")
            current_tick = -1
            note_count = 0
            while True:
                tick_jump = self.read_short()
                if tick_jump == 0: break
                current_tick += tick_jump
                
                current_layer = -1
                while True:
                    layer_jump = self.read_short()
                    if layer_jump == 0: break
                    current_layer += layer_jump
                    
                    inst = self.read_byte()
                    key = self.read_byte()
                    
                    vel = 100
                    pan = 100
                    pitch = 0
                    
                    if self.version >= 4:
                        vel = self.read_byte()     # 力度 0-100
                        pan = self.read_byte()     # 声道 0-200 (100是中间)
                        pitch = self.read_signed_short() # 音分微调

                    log(f"Tick: {current_tick:04d} | Layer: {current_layer:02d} | 乐器ID: {inst:02d} | 按键Key: {key} | 力度: {vel}% | 声像: {pan} | 微调音分: {pitch}")
                    note_count += 1
                    
            log(f"共读取了 {note_count} 个音符。")

            # --- 3. Layers (轨道层信息) ---
            # 如果你的音乐听起来乱，往往是因为某些轨道被静音，或者不同轨道音量不同，被强转脚本忽略了
            log("\n[3. 轨道层信息 Layers]")
            for i in range(layer_count):
                layer_name = self.read_string()
                lock = False
                if self.version >= 4:
                    lock = self.read_byte() == 1
                volume = self.read_byte()
                stereo = 100
                if self.version >= 2:
                    stereo = self.read_byte()
                log(f"层 {i}: 名称='{layer_name}', 音量={volume}%, 声像={stereo}, 锁定={lock}")

            # --- 4. Custom Instruments (自定义乐器) ---
            log("\n[4. 自定义乐器 Custom Instruments]")
            custom_inst_count = self.read_byte()
            log(f"自定义乐器数量: {custom_inst_count}")
            for i in range(custom_inst_count):
                inst_name = self.read_string()
                sound_file = self.read_string()
                pitch_val = self.read_byte()
                press_key = self.read_byte()
                # 自定义乐器的ID从 vanilla_inst_count 开始递增
                log(f"自定义ID {vanilla_inst_count + i}: 名称='{inst_name}', 绑定的音频文件='{sound_file}', 基准音高={pitch_val}, 钢琴键对应={press_key}")

            log("\n========== 解析结束 ==========")
            
        self.f.close()

if __name__ == "__main__":
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到文件: {INPUT_FILE}")
    else:
        parser = NBSParser(INPUT_FILE)
        parser.parse(DUMP_FILE)
        print(f"✅ 解包完毕！所有原始数据已保存到 {DUMP_FILE}，请打开该文本文件查看详细结构。")