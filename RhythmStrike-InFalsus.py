import csv
import os
import configparser
import glob

def get_bpm_from_events(events_path):
    try:
        with open(events_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 4 and row[2] == "BEATS_PER_MINUTE":
                    return float(row[3])
    except: pass
    return 120.0

def convert_to_spc_final(input_csv, output_spc, bpm, delay_sec):
    TICKS_PER_MEASURE = 5040
    DENOMINATOR = 24
    TRACK_WIDTH = 4
    
    ticks_per_ms = (bpm * 5040) / 60000
    ms_per_beat = 60000 / bpm
    delay_ms = int(delay_sec * 1000)
    
    # 辅助函数：将逻辑轨道转换为 In Falsus 中心坐标
    def get_center(l, w):
        return int((l + w / 2) * TRACK_WIDTH)

    all_objects = []
    strike_indices = []
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0].startswith('#'): continue
            all_objects.append(row)
            if row[0] == "STRIKE":
                strike_indices.append(len(all_objects) - 1)

    # 预处理 STRIKE 方向
    last_determined_mode = 4 
    for i in range(len(strike_indices)):
        idx = strike_indices[i]
        curr_row = all_objects[idx]
        curr_lane = float(curr_row[2])
        if curr_row[4] == "ANY":
            if i + 1 < len(strike_indices):
                next_lane = float(all_objects[strike_indices[i+1]][2])
                target_mode = 4 if next_lane > curr_lane else (16 if next_lane < curr_lane else (16 if last_determined_mode == 4 else 4))
            else:
                target_mode = 16 if last_determined_mode == 4 else 4
            all_objects[idx][4] = "LEFT" if target_mode == 16 else "RIGHT"
            last_determined_mode = target_mode
        else:
            last_determined_mode = 16 if curr_row[4] == "LEFT" else 4

    spc_lines = [f"chart({bpm:.2f},4.00)", f"bpm({delay_ms},{bpm:.2f},4.00)"]
    active_slider = None 

    def flush_global_slider(end_ms, end_coord, end_width_num):
        nonlocal active_slider
        if active_slider:
            s_ms, s_coord, s_width_num = active_slider
            duration = max(0, end_ms - s_ms)
            spc_lines.append(f"skyarea({s_ms},{s_coord},{DENOMINATOR},{s_width_num},{end_coord},{DENOMINATOR},{end_width_num},0,0,{duration},0)")
            active_slider = None

    for row in all_objects:
        obj_type = row[0]
        try:
            m, t = map(int, row[1].split(':'))
            abs_ms = int(((m * TICKS_PER_MEASURE) + t) / ticks_per_ms) + delay_ms
        except: continue

        if obj_type == "TAP":
            orig_lane = float(row[2])
            orig_width = float(row[3])
            beats = float(row[4])
            
            # --- 核心拆分逻辑 ---
            target_parts = [] # 存储拆分后的 (lane, width)
            
            temp_lane = orig_lane
            temp_width = orig_width
            
            # 1. 拆分左边轨 (Lane 0)
            if temp_lane == 0 and temp_width > 1:
                target_parts.append((0.0, 1.0))
                temp_lane = 1.0
                temp_width -= 1.0
            
            # 2. 拆分右边轨 (Lane 5)
            if temp_lane + temp_width > 5.0:
                # 如果剩余部分覆盖了 Lane 5
                if temp_lane < 5.0:
                    # 中间还有一部分 (1-4轨之间)
                    mid_width = 5.0 - temp_lane
                    target_parts.append((temp_lane, mid_width))
                    target_parts.append((5.0, 1.0))
                else:
                    # 只剩第5轨
                    target_parts.append((5.0, 1.0))
                temp_width = 0 # 处理完毕
            elif temp_width > 0:
                # 没有触及第5轨，直接加入剩余部分
                target_parts.append((temp_lane, temp_width))

            # 3. 生成拆分后的指令
            for p_lane, p_width in target_parts:
                w_num = int(p_width)
                lane = int(p_lane)
                if beats == 0:
                    spc_lines.append(f"tap({abs_ms},{w_num},{lane})")
                else:
                    dur_ms = int(beats * ms_per_beat/4)
                    spc_lines.append(f"hold({abs_ms},{lane},{w_num},{dur_ms})")
        
        elif obj_type == "STRIKE":
            lane_idx = float(row[2])
            width_val = float(row[3])
            center = get_center(lane_idx, width_val)
            w_num = int(width_val * TRACK_WIDTH)
            mode = 16 if row[4] == "LEFT" else 4
            spc_lines.append(f"flick({abs_ms},{center},{DENOMINATOR},{w_num},{mode})")

        elif obj_type == "SLIDER":
            lane_idx = float(row[2])
            width_val = float(row[3])
            center = get_center(lane_idx, width_val)
            w_num = int(width_val * TRACK_WIDTH)
            if row[4] == "START":
                if active_slider: flush_global_slider(abs_ms, center, w_num)
                active_slider = (abs_ms, center, w_num)
            elif row[4] == "END":
                flush_global_slider(abs_ms, center, w_num)

    with open(output_spc, 'w', encoding='utf-8') as f:
        f.write("\n".join(spc_lines))

def process_root_folder(root_path):
    # 遍历根目录下所有子目录
    for folder_name in os.listdir(root_path):
        folder_path = os.path.join(root_path, folder_name)
        if not os.path.isdir(folder_path): continue
        
        meta_path = os.path.join(folder_path, "meta.ini")
        events_path = os.path.join(folder_path, "events.csv")
        
        if os.path.exists(meta_path) and os.path.exists(events_path):
            print(f"---\n正在处理歌曲文件夹: {folder_name}")
            
            # 1. 解析 meta.ini 获取 delay
            config = configparser.ConfigParser()
            try:
                config.read(meta_path, encoding='utf-8')
                delay = float(config.get('general', 'delay', fallback=0.0))
            except Exception as e:
                print(f"解析 {meta_path} 失败: {e}")
                delay = 0.0
            
            # 2. 从 events.csv 获取 BPM
            bpm = get_bpm_from_events(events_path)
            print(f"读取到 BPM: {bpm}, Delay: {delay}")
            
            # 3. 搜索所有 chart{n}.csv 谱面文件
            chart_files = glob.glob(os.path.join(folder_path, "chart*.csv"))
            for chart_csv in chart_files:
                output_spc = chart_csv.replace(".csv", ".spc")
                print(f"正在转换: {os.path.basename(chart_csv)} -> {os.path.basename(output_spc)}")
                convert_to_spc_final(chart_csv, output_spc, bpm, delay)

if __name__ == "__main__":
    # 指定你的根文件夹路径，'.' 代表当前文件夹
    ROOT_DIR = r'./' 
    process_root_folder(ROOT_DIR)