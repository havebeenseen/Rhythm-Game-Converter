import os

def findSong(folder):
    Files = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".osu"):
                file_path = os.path.join(root, file)
                Files.append(file_path)
    return Files

def findLine(lines,t):
    for index,line in enumerate(lines):
        if t in line:
            return index
    return None

def isTaikoFile(fileName):
    try:
        with open(fileName,"r",encoding='utf-8') as fp:
            file = fp.read()
    except:
        print(fileName+"不是utf-8格式")
        return False
    
    lines = file.split('\n')
    modeIndex = findLine(lines,"Mode:")
    if not modeIndex: return False
    mode = int(lines[modeIndex].split(":")[-1])
    if mode!=1:
        # print(fileName+"不是Taiko谱面")
        return False
    return True

def getTaikoInfo(line):
    pars = line.split(',')
    startTime = int(pars[2])
    objectType = int(pars[3])
    noteType = int(pars[4])

    isBig = False
    isRed = False
    endTime = 0
    group = False
    
    if(objectType&1 == 1):
        endTime = 0
    elif(objectType&2 == 2):
        endTime = 0
    elif(objectType&8 == 8):
        endTime = int(pars[5])
        
    if (objectType&4 == 4):
        group = True
    else:
        group = False
    
    if(noteType&4 == 4):
        isBig = True
    else:
        isBig = False
        
    if(noteType&2 == 2 or noteType&8 == 8):
        isRed = False
    else:
        isRed = True
    
    return [isBig,isRed,startTime,endTime,group]

def getMania(notes):
    maniaNotes = []
    preHand = 0
    nowHand = 1
    isRedLast = False
    lastSame = False
    
    for note in notes:
        isBig,isRed,start,end,group = note
        if end:
            isRed = not isRedLast
        
        if isBig:
            if isRed:
                maniaNotes.append((2,start,end,group))
                maniaNotes.append((3,start,end,group))
                lastSame = False
            else:
                maniaNotes.append((1,start,end,group))
                maniaNotes.append((4,start,end,group))
                lastSame = False
        else:
            if isRed:
                if isRedLast:
                    nowHand = 1-preHand
                    track = 2 if nowHand==0 else 3
                    maniaNotes.append((track,start,end,group))
                    lastSame = False
                else:
                    if not lastSame:
                        nowHand = preHand
                        track = 2 if nowHand==0 else 3
                        maniaNotes.append((track,start,end,group))
                        lastSame = True
                    else:
                        nowHand = 1-preHand
                        track = 2 if nowHand==0 else 3
                        maniaNotes.append((track,start,end,group))
                        lastSame = False
            else:
                if not isRedLast:
                    nowHand = 1-preHand
                    track = 1 if nowHand==0 else 4
                    maniaNotes.append((track,start,end,group))
                    lastSame = False
                else:
                    if not lastSame:
                        nowHand = preHand
                        track = 1 if nowHand==0 else 4
                        maniaNotes.append((track,start,end,group))
                        lastSame = True
                    else:
                        nowHand = 1-preHand
                        track = 1 if nowHand==0 else 4
                        maniaNotes.append((track,start,end,group))
                        lastSame = False
        
        isRedLast = isRed    
        preHand = nowHand
        
    return maniaNotes




def work(inputFileName):
    songName = inputFileName[:-4]
    ouputFileName = songName+"[4k].osu"
    if not isTaikoFile(inputFileName): return
    
    print(inputFileName)
    with open(inputFileName,"r",encoding='utf-8') as fp:
        file = fp.read()
    lines = file.split('\n')

    modeIndex = findLine(lines,"Mode:")
    lines[modeIndex] = 'Mode: 3'
    keyIndex = findLine(lines,"CircleSize:")
    lines[keyIndex] = 'CircleSize:4'
    BeatmapID = findLine(lines,"BeatmapID:")
    if BeatmapID:
        lines[BeatmapID] = 'BeatmapID:0'
    BeatmapSetID = findLine(lines,"BeatmapSetID:")
    if BeatmapSetID:
        lines[BeatmapSetID] = 'BeatmapSetID:-1'

    hitObejectIndex = findLine(lines,"[HitObjects]")
    timingPointsIndex = findLine(lines,"[TimingPoints]")

    for i in range(timingPointsIndex,hitObejectIndex):
        timeline = lines[i]
        pars = timeline.split(',')
        if len(pars) < 2: continue
        pars[1] = float(pars[1])
        if pars[1] < 0:
            pars[1] = -100
        pars[1] = str(pars[1])
        lines[i] = ','.join(pars)

    notes = []
    for i in range(hitObejectIndex+1,len(lines)):
        line = lines[i]
        if ',' not in line:
            break
        info = getTaikoInfo(line)
        notes.append(info)
        
    maniaNotes = getMania(notes)
    maniaLines = []
    for note in maniaNotes:
        track,start,end,group = note
        if end == 0:
            maniaLine = f"{(track-1)*128+64},192,{start},{1|(4 if group else 0)},0,0:0:0:0:"
        else:
            maniaLine = f"{(track-1)*128+64},192,{start},{128|(4 if group else 0)},0,{end},0,0:0:0:"
        maniaLines.append(maniaLine)

    maniaOSU = lines[:hitObejectIndex+1]+maniaLines
    maniaOSU = "\n".join(maniaOSU)
    with open(ouputFileName,"w",encoding='utf-8') as fp2:
        fp2.write(maniaOSU)
        
if __name__ == '__main__':
    files = findSong(r"./")
    for file in files:
        work(file)