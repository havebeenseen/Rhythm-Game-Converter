import os

def findLine(lines,t):
    for index,line in enumerate(lines):
        if t in line:
            return index
    return ""


def findSong(folder):
    Files = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".osu"):
                file_path = os.path.join(root, file)
                Files.append(file_path)
    return Files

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

def getNotes(lines,hitObejectIndex):
    notes = []
    for i in range(hitObejectIndex+1,len(lines)):
        line = lines[i]
        if "," not in line:
            break
        note = getNote(line)
        notes.append(note)
    return notes


def work(inputFileName):
    with open(inputFileName,"r",encoding='utf-8') as fp:
        file = fp.read()
    lines = file.split('\n')

    modeIndex = findLine(lines,"Mode:")
    mode = int(lines[modeIndex].split(":")[-1])
    if mode!=3:
        print(inputFileName+"不是mania谱面")
        return
    lines[modeIndex] = 'Mode: 3'
    
    keyIndex = findLine(lines,"CircleSize:")
    cs = int(lines[keyIndex].split(":")[-1])
    if cs != 4:
        print(inputFileName+"不是4k谱面")
        return
    
    lines[keyIndex] = 'CircleSize:7'
    BeatmapID = findLine(lines,"BeatmapID:")
    lines[BeatmapID] = 'BeatmapID:0'
    BeatmapSetID = findLine(lines,"BeatmapSetID:")
    lines[BeatmapSetID] = 'BeatmapSetID:-1'
    TagsIndex = findLine(lines,"Tags:")
    lines[TagsIndex] = lines[TagsIndex]+" 4kT7k"
    CreatorIndex = findLine(lines,"Creator:")
    lines[CreatorIndex] = "Creator:4kT7k"
    hitObejectIndex = findLine(lines,"[HitObjects]")
    
    try:
        notes = getNotes(lines,hitObejectIndex)
    except:
        print(inputFileName+" getNotes出错")
        return
    
    bias = 5
    x4k = dict()
    x4k.update({64+i:0 for i in range(-bias,bias+1)})
    x4k.update({192+i:1 for i in range(-bias,bias+1)})
    x4k.update({320+i:2 for i in range(-bias,bias+1)})
    x4k.update({448+i:3 for i in range(-bias,bias+1)})
    x7k = [36,109,182,256,329,402,475]
    
    newLines = []
    for i,note in enumerate(notes):
        x = x4k[note['x']]
        temp = ":".join(note['temp'][1:])
        newLine = f"{x7k[x]},192,{note['time']},{note['type']},{note['hitSound']},{note['endTime']}:{temp}"
        newLines.append(newLine)
        
        if x<4:
            newLine = f"{x7k[6-x]},192,{note['time']},{note['type']},{note['hitSound']},{note['endTime']}:{temp}"
            newLines.append(newLine)
        
    NewOSU = lines[:hitObejectIndex+1]+newLines
    NewOSU = "\n".join(NewOSU)
    ouputFileName = inputFileName[:-4]+"[4kT7k].osu"
    with open(ouputFileName,"w",encoding='utf-8') as fp2:
        fp2.write(NewOSU)

if __name__ == '__main__':
    files = findSong("./")
    for file in files:
        print(file)
        work(file)
