from collections import Counter
KNOWN={x.lower():x for x in ["MIT","Apache-2.0","BSD-2-Clause","BSD-3-Clause","ISC","MPL-2.0","GPL-2.0-only","GPL-3.0-only","GPL-2.0-or-later","GPL-3.0-or-later","LGPL-2.1-only","LGPL-3.0-only","AGPL-3.0-only","Unlicense","CC0-1.0","Zlib"]}
ALIASES={"apache 2.0":"Apache-2.0","apache license 2.0":"Apache-2.0","mit license":"MIT","bsd 3-clause":"BSD-3-Clause","bsd 2-clause":"BSD-2-Clause"}
def analyze(p):
    packages=p.get("packages")
    if not isinstance(packages,list) or not 1<=len(packages)<=300:raise ValueError("Packages must be an array of 1–300 objects")
    rows=[];seen=set();counts=Counter()
    for obj in packages:
        if not isinstance(obj,dict):raise ValueError("Every package must be an object")
        name=obj.get("name");version=obj.get("version");lic=obj.get("license")
        if not isinstance(name,str) or not name.strip() or len(name)>150:raise ValueError("Package name needs 1–150 characters")
        if not isinstance(version,str) or not version.strip() or len(version)>50:raise ValueError("Version needs 1–50 characters")
        if lic is not None and (not isinstance(lic,str) or len(lic)>180):raise ValueError("License must be a string up to 180 characters, or null")
        key=(name,version)
        if key in seen:raise ValueError(f"Duplicate package/version: {name} {version}")
        seen.add(key)
        raw=(lic or "").strip(); val=KNOWN.get(raw.lower()) or ALIASES.get(raw.lower())
        if val:status="Recognized ID";normalized=val
        elif not raw or raw.upper() in ("NOASSERTION","NONE","UNKNOWN","UNLICENSED"):status="Missing/unspecified";normalized="—"
        else:status="Manual review";normalized="—"
        counts[status]+=1
        rows.append([name,version,raw or "—",normalized,status])
    ordered={"Missing/unspecified":0,"Manual review":1,"Recognized ID":2}
    rows.sort(key=lambda r:(ordered[r[-1]],r[0].casefold(),r[1]))
    return {"summary":"Metadata inventory only. Recognized ID is not legal clearance, license compatibility, or validation of upstream files. Unknown identifiers may be valid SPDX IDs outside this limited catalog.","metrics":[{"label":"Packages","value":len(packages)},{"label":"Recognized IDs","value":counts["Recognized ID"]},{"label":"Needs review","value":len(packages)-counts["Recognized ID"]}],"columns":["Package","Version","Supplied license","Normalized ID","Review status"],"rows":rows}
