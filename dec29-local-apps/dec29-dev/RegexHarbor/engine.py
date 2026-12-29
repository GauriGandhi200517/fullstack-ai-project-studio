"""Bounded fixed-width pattern matching, no regex execution."""
def analyze(p):
    pat=p.get("pattern"); txt=p.get("text")
    if not isinstance(pat,str) or not 1<=len(pat)<=100:raise ValueError("Pattern must contain 1–100 characters")
    if not isinstance(txt,str) or len(txt)>5000:raise ValueError("Text must be at most 5000 characters")
    left=pat.startswith("^")
    if left:pat=pat[1:]
    right=pat.endswith("$") and not pat.endswith("\\$")
    if right:pat=pat[:-1]
    def sh(c):
        return {"d":lambda x:"0"<=x<="9","w":lambda x:x=="_" or x.isascii() and x.isalnum(),"s":lambda x:x in " \t\r\n"}.get(c)
    def literal(c):return lambda x:x==c
    i=0; atoms=[]
    while i<len(pat):
        c=pat[i];i+=1
        if c in "*+?{}()|^$":raise ValueError("Only fixed-width patterns are supported; no quantifiers, groups, or alternation")
        if c==".":
            atoms.append(lambda x:x!="\n");continue
        if c=="\\":
            if i==len(pat):raise ValueError("Trailing escape")
            c=pat[i];i+=1
            if c.isalnum() and not sh(c):raise ValueError("Invalid escape; supported: d, w, s")
            atoms.append(sh(c) or literal(c));continue
        if c=="[":
            j=pat.find("]",i)
            if j<0:raise ValueError("Unclosed character class")
            chars=pat[i:j];i=j+1
            if not chars or any(x in chars for x in "^\\["):raise ValueError("Use simple positive character classes")
            allowed=set();k=0
            while k<len(chars):
                if k+2<len(chars) and chars[k+1]=="-":
                    a,b=chars[k],chars[k+2];k+=3
                    if ord(a)>ord(b) or not a.isascii() or not b.isascii():raise ValueError("Invalid ASCII class range")
                    allowed.update(chr(v) for v in range(ord(a),ord(b)+1))
                else:allowed.add(chars[k]);k+=1
            atoms.append(lambda x,s=frozenset(allowed):x in s);continue
        if c=="]":raise ValueError("Unexpected class terminator")
        atoms.append(literal(c))
    if not atoms:raise ValueError("Pattern needs at least one matching token")
    width=len(atoms);n=len(txt);matches=[];count=0;pos=0
    while pos+width<=n:
        if left and pos!=0:break
        if right and pos+width!=n:pos+=1;continue
        if all(fn(txt[pos+j]) for j,fn in enumerate(atoms)):
            count+=1
            if len(matches)<150:matches.append([pos,pos+width,txt[pos:pos+width]])
            pos+=width
        else:pos+=1
    return {"summary":"Fixed-width, non-overlapping search. Offsets are Python Unicode character positions; end is exclusive. First 150 matches shown.","metrics":[{"label":"Matches","value":count},{"label":"Token width","value":width},{"label":"Text characters","value":n}],"columns":["Start","End","Matched text"],"rows":matches}
