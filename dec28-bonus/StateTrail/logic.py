"""Deterministic finite-state validation, reachability and trace."""
from collections import deque

def parse_lines(value, max_lines):
    if not isinstance(value, str) or len(value) > 16000:
        raise ValueError("Use bounded plain text.")
    lines = [x.strip() for x in value.splitlines() if x.strip()]
    if len(lines) > max_lines: raise ValueError("Too many lines.")
    return lines

def analyze(data):
    states = parse_lines(data.get("states"), 40)
    if not states or len(set(states)) != len(states): raise ValueError("States must be unique and non-empty.")
    if any(len(x)>40 or "|" in x for x in states): raise ValueError("State names must be at most 40 characters and cannot include |.")
    start = data.get("start")
    if start not in states: raise ValueError("Initial state must be listed.")
    trans = {}
    edges = []
    for line in parse_lines(data.get("transitions"), 200):
        fields = [x.strip() for x in line.split("|")]
        if len(fields) != 3: raise ValueError("Transition lines use source | event | destination.")
        a, event, b = fields
        if a not in states or b not in states or not event or len(event)>40: raise ValueError("Unknown state or empty/long event in transition.")
        key = (a,event)
        if key in trans: raise ValueError("Each source/event pair must have exactly one destination.")
        trans[key] = b
        edges.append([a,event,b])
    seen = {start}
    todo = deque([start])
    while todo:
        s=todo.popleft()
        for (source,event), dest in trans.items():
            if source==s and dest not in seen:
                seen.add(dest); todo.append(dest)
    current=start
    trace=[]
    for event in parse_lines(data.get("events"), 100):
        dest=trans.get((current,event))
        trace.append({"source":current,"event":event,"destination":dest,"accepted":dest is not None})
        if dest is None: break
        current=dest
    terminal=[s for s in states if not any(a==s for a,event in trans)]
    return {"states":[{"name":s,"reachable":s in seen,"terminal":s in terminal} for s in states],
            "transitions":edges,"initial":start,"final":current,"trace":trace,
            "reachable":len(seen), "unreachable":[s for s in states if s not in seen],
            "accepted":all(t["accepted"] for t in trace)}
