import os
import copy

tags = ['jack','Jack','JACK']

def findLine(lines,t):
    for index,line in enumerate(lines):
        if t in line:
            return index
    return ""

def isJackSong(fileName):
    try:
        with open(fileName,"r",encoding='utf-8') as fp:
            file = fp.read()
    except:
        print(fileName+"不是utf-8格式")
        return False
    lines = file.split('\n')
    MetadataIndex = findLine(lines,'[Metadata]')
    DifficultyIndex = findLine(lines,'[Difficulty]')
    
    if MetadataIndex=='' or DifficultyIndex=='':
        return False
    
    for index in range(MetadataIndex+1,DifficultyIndex):
        for word in tags:
            if word in lines[index]:
                return True
    return False

def findJackSong(folder,force=False):
    jackFiles = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".osu"):
                file_path = os.path.join(root, file)
                if force or isJackSong(file_path):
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

def getNotes(lines,hitObejectIndex):
    notes = []
    for i in range(hitObejectIndex+1,len(lines)):
        line = lines[i]
        if "," not in line:
            break
        note = getNote(line)
        notes.append(note)
    return notes


def work(inputFileName,force=False):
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
    
    lines[keyIndex] = 'CircleSize:8'
    BeatmapID = findLine(lines,"BeatmapID:")
    lines[BeatmapID] = 'BeatmapID:0'
    BeatmapSetID = findLine(lines,"BeatmapSetID:")
    lines[BeatmapSetID] = 'BeatmapSetID:-1'
    TagsIndex = findLine(lines,"Tags:")
    lines[TagsIndex] = lines[TagsIndex]+" jack8k"
    CreatorIndex = findLine(lines,"Creator:")
    lines[CreatorIndex] = "Creator:jack8k"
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
    x8k = [32,96,160,224,288,352,416,480]
    
    newLines = []
    cur = 0
    deltaTime = 3

    for i,note in enumerate(notes):
        newnote = note.copy()
        if i>0 and newnote['time']-notes[i-1]['time']>deltaTime:
            cur ^= 1
        if newnote['x'] not in x4k:
            print(inputFileName+"出现非4k轨道")
            continue
        newnote['x'] = x8k[x4k[newnote['x']]+cur*4]
        temp = ":".join(newnote['temp'][1:])
        newLine = f"{newnote['x']},192,{newnote['time']},{newnote['type']},{newnote['hitSound']},{newnote['endTime']}:{temp}"
        newLines.append(newLine)
        
    jack8kOSU = lines[:hitObejectIndex+1]+newLines
    jack8kOSU = "\n".join(jack8kOSU)
    ouputFileName = inputFileName[:-4]+"[jack8k].osu"
    with open(ouputFileName,"w",encoding='utf-8') as fp2:
        fp2.write(jack8kOSU)

if __name__ == '__main__':
    jackFiles = findJackSong("./",force=True)
    for file in jackFiles:
        print(file)
        work(file)
