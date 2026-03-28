import os

x4k = {64:1,192:2,320:3,448:4}
x6k = {42:0,128:1,213:2,298:3,384:4,469:5}

DENOMINATOR = 24
TRACK_WIDTH = 4

def findLine(lines,t):
    for index,line in enumerate(lines):
        if t in line:
            return index
    return ""

def checkWord(lines,index,word):
    ids = findLine(lines,index)
    if ids==-1:
        return False
    return word in lines[ids]
    
def findSong(folder):
    jackFiles = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".osu"):
                file_path = os.path.join(root, file)
                jackFiles.append(file_path)
    return jackFiles

def getNote(line):
    # x,y,时间,物件类型,打击音效,物件参数,打击音效组(0:0:0:0:)
    # x,y,开始时间,物件类型,长键音效,结束时间,长键音效组(0:0:0:0:)
    note = {}
    temp = line.split(':')
    info = temp[0].split(',')
    # print(info)
    note['x'] = int(info[0])
    note['y'] = int(info[1])
    note['time'] = int(info[2])
    note['type'] = int(info[3])
    note['hitSound'] = int(info[4])
    note['endTime'] = int(info[5])
    note['temp'] = temp
    note['line'] = line
    return note

def getNotes(lines):
    hitObejectIndex = findLine(lines,"[HitObjects]")
    notes = []
    for i in range(hitObejectIndex+1,len(lines)):
        line = lines[i]
        if "," not in line:
            break
        note = getNote(line)
        notes.append(note)
    return notes

def getTimePoints(lines):
    hitObejectIndex = findLine(lines,"[HitObjects]")
    timingPointsIndex = findLine(lines,"[TimingPoints]")
    timingPoints = []
    for i in range(timingPointsIndex+1,hitObejectIndex):
        timeline = lines[i]
        pars = timeline.split(',')
        if len(pars) < 2: break
        timingPoints.append(pars)
    return timingPoints

def getKey(lines):
    keyIndex = findLine(lines,"CircleSize:")
    key = int(lines[keyIndex][11:])
    return key

def getBPM(length):
    length = float(length)
    return 60000/length
    
def getSpeed(length):
    length = float(length)
    length = abs(length)
    return 100/length

def get_center(l, w):
    return int((l + w / 2) * TRACK_WIDTH)

## 根据x坐标提取第几键，带偏移容错
def choose(nx,xs):
    dis = 999
    c = 0
    for x,i in xs.items():
        if abs(x-nx)<dis:
            c = i
            dis = abs(x-nx)
    return c

def main(filespath,ln=False,sv=False,flick=False):
    files = findSong(filespath)

    for inputFileName in files:
        print(inputFileName)
        with open(inputFileName,"r",encoding='utf-8') as fp:
            file = fp.read()
        lines = file.split('\n')

        # modeIndex = findLine(lines,"Mode:")
        # lines[modeIndex] = 'Mode: 3'
        # lines[keyIndex] = 'CircleSize:7'
        # BeatmapID = findLine(lines,"BeatmapID:")
        # lines[BeatmapID] = 'BeatmapID:0'
        # BeatmapSetID = findLine(lines,"BeatmapSetID:")
        # lines[BeatmapSetID] = 'BeatmapSetID:-1'
        # TagsIndex = findLine(lines,"Tags:")
        # lines[TagsIndex] = lines[TagsIndex]+" 4kT7k"
        # CreatorIndex = findLine(lines,"Creator:")
        # lines[CreatorIndex] = "Creator:4kT7k"

        key = getKey(lines)
        notes = getNotes(lines)
        timingPoints = getTimePoints(lines)
        newLines = []
        flick_last_time = -1
        flick_last_dir = 4
            
        for timingPoint in timingPoints:
            data = float(timingPoint[1])
            time = int(float(timingPoint[0]))
            beat = float(timingPoint[2])
            if data>0:
                bpm = getBPM(data)
                newLine = f"bpm({time},{bpm:.2f},{beat:.2f})"
            elif sv:
                speed = getSpeed(data)
                newLine = f"track({time},{speed:.2f})"
            newLines.append((time,newLine))
        # print(timingPoints)
        
        for i,note in enumerate(notes):
            if key==4:
                x = choose(note['x'],x4k)
            elif key == 6:
                x = choose(note['x'],x6k)
            else:
                print("key映射不存在")
                break
            
            if note['type'] >= 128:
                if ln:
                    newLine = f"hold({note['time']},{x},1,{note['endTime']-note['time']})"
                else:
                    newLine = f"tap({note['time']},1,{x})"
            else:
                newLine = f"tap({note['time']},1,{x})"
                
            newLines.append((note['time'],newLine))
            
            if flick and note['time']>flick_last_time:
                flick_last_time = note['time']
                flick_last_dir = 16 if flick_last_dir==4 else 4
                
                center = get_center(x, 1)
                newLine = f"flick({note['time']},{center},{DENOMINATOR},{TRACK_WIDTH},{flick_last_dir})"
                newLines.append((note['time'],newLine))
        
        bpm = getBPM(timingPoints[0][1])
        inFalsus = f"chart({bpm:.2f},4.00)\n"
        # newLines.sort(key=lambda x:x[0])
        for line in newLines:
            inFalsus += line[1]+"\n"
            
        if flick:
            ouputFileName = inputFileName[:-4]+"[Flick].spc"
        else:
            ouputFileName = inputFileName[:-4]+".spc"
        with open(ouputFileName,"w",encoding='utf-8') as fp2:
            fp2.write(inFalsus)

if __name__ == '__main__':
    main("./new",flick=True)