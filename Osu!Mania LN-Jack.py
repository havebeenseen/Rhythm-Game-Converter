import os

tags = ['long note','LN','ln']

def findLine(lines,t):
    for index,line in enumerate(lines):
        if t in line:
            return index
    return ""

def isLNFile(fileName):
    try:
        with open(fileName,"r",encoding='utf-8') as fp:
            file = fp.read()
    except:
        print(fileName+"不是utf-8格式")
        return False
    lines = file.split('\n')
    MetadataIndex = findLine(lines,'[Metadata]')
    DifficultyIndex = findLine(lines,'[Difficulty]')
    
    for index in range(MetadataIndex+1,DifficultyIndex):
        for word in tags:
            if word in lines[index]:
                return True
    return False
    
def findLNFiles(folder):
    lnFiles = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".osu"):
                file_path = os.path.join(root, file)
                if isLNFile(file_path):
                    lnFiles.append(file_path)
    return lnFiles


def work(inputFileName,ouputFileName,div=1):
    with open(inputFileName,"r",encoding='utf-8') as fp:
        file = fp.read()
    lines = file.split('\n')
    BeatmapID = findLine(lines,"BeatmapID:")
    lines[BeatmapID] = 'BeatmapID:0'
    BeatmapSetID = findLine(lines,"BeatmapSetID:")
    lines[BeatmapSetID] = 'BeatmapSetID:-1'
    hitObejectIndex = findLine(lines,"[HitObjects]")
    timingPointsIndex = findLine(lines,"[TimingPoints]")
    
    
    def getTimePoint(line):
        # time,beatLength,meter,sampleSet,sampleIndex,volume,uninherited,effects
        info = line.split(',')
        timePoint = {}
        timePoint["time"] = int(info[0])
        timePoint["beatLength"] = float(info[1])
        timePoint["meter"] = int(info[2])
        timePoint["sampleSet"] = int(info[3])
        timePoint["sampleIndex"] = int(info[4])
        timePoint["volume"] = int(info[5])
        timePoint["line"] = line
        return timePoint

    def getTimePoints(redOnly=True):
        timePoints = []
        for i in range(timingPointsIndex+1,hitObejectIndex):
            line = lines[i]
            if "," not in line:
                break
            
            timePoint = getTimePoint(line)
            if redOnly and timePoint['beatLength']<0:
                continue
            
            timePoints.append(timePoint)
        return timePoints

    timePoints = getTimePoints()
    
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

    def getNotes():
        notes = []
        for i in range(hitObejectIndex+1,len(lines)):
            line = lines[i]
            if "," not in line:
                break
            note = getNote(line)
            notes.append(note)
        return notes
    
    notes = getNotes()
    
    def matchTimePoint(time):
        for i in range(len(timePoints)-1):
            if timePoints[i]['time']<=time and time <=timePoints[i+1]['time']:
                return timePoints[i]
        return timePoints[-1]

    def getNextTime(nowTime):
        timePoint = matchTimePoint(nowTime)
        nextTime = nowTime + timePoint['beatLength']/timePoint['meter']
        return round(nextTime)

    def getJackNotes(notes):
        jackNotes = []
        for note in notes:
            if note['type']<128:
                jackNotes.append(note)
                continue
            
            nowTime = note['time']
            while nowTime<=note['endTime']:
                newNote = note.copy()
                newNote['type'] = 1
                newNote['time'] = nowTime
                newNote['endTime'] = 0
                jackNotes.append(newNote)
                nowTime = getNextTime(nowTime)
            
            jackNotes.sort(key=lambda x:x['time'])
        return jackNotes

    jackNotes = getJackNotes(notes)

    jackLines = []
    for note in jackNotes:
        jackLine = f"{note['x']},{note['y']},{note['time']},{note['type']},{note['hitSound']},{note['endTime']}"
        note['temp'][0] = jackLine
        jackLine = ":".join(note['temp'])
        jackLines.append(jackLine)

    newOSU = lines[:hitObejectIndex+1]+jackLines
    newOSU = "\n".join(newOSU)
    
    with open(ouputFileName,"w",encoding='utf-8') as fp2:
        fp2.write(newOSU)


if __name__ == "__main__" :
    lnFiles = findLNFiles("./")
    for file in lnFiles:
        ouputFileName = file+"[LN2Jack].osu"
        print(file)
        work(file,ouputFileName,div=1)
