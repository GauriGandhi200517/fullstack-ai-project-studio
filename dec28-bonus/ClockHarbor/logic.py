"""DST-aware business-hour overlap for minute-aligned local date windows."""
from datetime import datetime, timedelta, timezone, date, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
UTC=timezone.utc

def unique_local(day, hour, zone):
    try:
        wall=datetime.combine(date.fromisoformat(day),time.fromisoformat(hour))
    except (TypeError,ValueError): raise ValueError("Use ISO date and HH:MM.")
    if not 1900<=wall.year<=2100: raise ValueError("Date must be between 1900 and 2100.")
    if wall.second or wall.microsecond or wall.tzinfo: raise ValueError("Minute-aligned local times only.")
    candidates=set()
    for fold in (0,1):
        dt=wall.replace(tzinfo=zone,fold=fold).astimezone(UTC)
        if dt.astimezone(zone).replace(tzinfo=None)==wall: candidates.add(dt)
    if len(candidates)!=1: raise ValueError("A window boundary is nonexistent or ambiguous because of a clock change; choose another time.")
    return candidates.pop()

def analyze(data):
    rows=data.get("people"); duration=data.get("duration")
    if not isinstance(rows,list) or not 2<=len(rows)<=6: raise ValueError("Enter 2–6 people.")
    if type(duration) is not int or not 15<=duration<=240: raise ValueError("Duration must be 15–240 minutes.")
    windows=[]
    for row in rows:
        if not isinstance(row,dict): raise ValueError("Invalid participant.")
        name=row.get("name"); tz=row.get("tz")
        if not isinstance(name,str) or not 1<=len(name.strip())<=40 or not isinstance(tz,str) or not 1<=len(tz)<=60 or tz.startswith(("/", ".")) or ".." in tz: raise ValueError("Invalid name or timezone.")
        try: zone=ZoneInfo(tz)
        except (ZoneInfoNotFoundError, ValueError): raise ValueError("Choose a supported IANA timezone.")
        day=row.get("day")
        if not isinstance(day,str) or len(day)!=10: raise ValueError("Use one local date per participant.")
        a=unique_local(day,row.get("start"),zone); b=unique_local(day,row.get("end"),zone)
        if b<=a or b-a>timedelta(hours=24): raise ValueError("Each same-day window needs an end after its start.")
        windows.append((name,zone,a,b))
    left=max(x[2] for x in windows); right=min(x[3] for x in windows)
    mins=max(0,int((right-left).total_seconds()//60))
    slots=[]
    if mins>=duration:
        anchor=left
        while anchor+timedelta(minutes=duration)<=right and len(slots)<12:
            end=anchor+timedelta(minutes=duration)
            slots.append({"utc":anchor.isoformat(),"local":[{"name":n,"timezone":str(z),
                   "start":anchor.astimezone(z).isoformat(timespec="minutes"),"end":end.astimezone(z).isoformat(timespec="minutes")} for n,z,a,b in windows]})
            anchor+=timedelta(minutes=15)
    return {"overlapMinutes":mins,"possible":bool(slots),"startUTC":left.isoformat() if mins else None,
            "endUTC":right.isoformat() if mins else None,"slots":slots,
            "windows":[{"name":n,"timezone":str(z),"startUTC":a.isoformat(),"endUTC":b.isoformat()} for n,z,a,b in windows]}
