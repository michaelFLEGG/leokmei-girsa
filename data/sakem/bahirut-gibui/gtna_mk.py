import json,sys
def mk(path,rows,why="בה10: שם מסומן"):
    json.dump([{"u":r[0],"old":r[1],"new":r[2],"why":r[3] if len(r)>3 else why} for r in rows],open(path,'w'),ensure_ascii=False,indent=0)
