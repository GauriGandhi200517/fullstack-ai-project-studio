"""Bounded synthetic learning/research tools. All functions pure, no model/API calls."""
import re, unicodedata, math
from collections import Counter

class InputError(ValueError):
    pass

def obj(v, fields):
    if not isinstance(v, dict) or set(v) != set(fields):
        raise InputError('Expected exactly: ' + ', '.join(fields))
    return v

def rows(v, maximum=50):
    if not isinstance(v, list) or len(v) > maximum:
        raise InputError(f'Expected list of at most {maximum} entries')
    return v

def txt(v, maximum=200, allowempty=False):
    if not isinstance(v, str) or len(v) > maximum or (not allowempty and (not v.strip())):
        raise InputError(f'Expected text of at most {maximum} characters')
    return v

def integer(v, lo=0, hi=100000):
    if type(v) is not int or not lo <= v <= hi:
        raise InputError(f'Expected integer in [{lo}, {hi}]')
    return v

def ident(v):
    if not isinstance(v, str) or not re.fullmatch('[A-Za-z0-9_-]{1,40}', v):
        raise InputError('IDs must be 1–40 letters, digits, underscores or hyphens')
    return v

def unique_ids(values):
    if len(values) != len(set(values)):
        raise InputError('IDs must be unique')

def report(metrics, tables, notes):
    return {'metrics': metrics, 'tables': [{'title': title, 'columns': cols, 'rows': rs} for title, cols, rs in tables], 'notes': notes}

def credit_equiv(d):
    obj(d, ['requirements', 'courses'])
    req = {}
    for r in rows(d['requirements']):
        obj(r, ['bucket', 'credits'])
        b = ident(r['bucket'])
        if b in req:
            raise InputError('Duplicate requirement bucket')
        req[b] = integer(r['credits'], 1, 300)
    seen = []
    earned = Counter()
    skipped = []
    for r in rows(d['courses']):
        obj(r, ['id', 'bucket', 'credits', 'accepted'])
        cid = ident(r['id'])
        seen.append(cid)
        b = ident(r['bucket'])
        c = integer(r['credits'], 1, 60)
        if type(r['accepted']) is not bool:
            raise InputError('accepted must be Boolean')
        if b not in req or not r['accepted']:
            skipped.append([cid, b, c, 'Unmapped' if b not in req else 'Not accepted'])
        else:
            earned[b] += c
    unique_ids(seen)
    out = [[b, n, earned[b], max(n - earned[b], 0), max(earned[b] - n, 0)] for b, n in req.items()]
    return report({'Required credits': sum(req.values()), 'Accepted mapped': sum(earned.values()), 'Bucket deficits': sum((x[3] for x in out))}, [('Credit by bucket', ['Bucket', 'Required', 'Accepted', 'Deficit', 'Surplus'], out), ('Not applied', ['Course', 'Bucket', 'Credits', 'Reason'], skipped)], ['Buckets cannot share credits. This is a hypothetical audit, not an official degree decision.'])

def argument_lattice(d):
    obj(d, ['claims', 'links'])
    cs = {}
    for r in rows(d['claims'], 40):
        obj(r, ['id', 'statement'])
        i = ident(r['id'])
        if i in cs:
            raise InputError('Duplicate claim ID')
        cs[i] = txt(r['statement'])
    out = []
    adj = {i: [] for i in cs}
    ins = Counter()
    challenges = Counter()
    seen = set()
    for r in rows(d['links'], 100):
        obj(r, ['from', 'to', 'kind'])
        a, b = (ident(r['from']), ident(r['to']))
        if a not in cs or b not in cs or a == b or (r['kind'] not in ('supports', 'challenges')):
            raise InputError('Invalid claim edge')
        key = (a, b, r['kind'])
        if key in seen:
            raise InputError('Duplicate claim edge')
        seen.add(key)
        if r['kind'] == 'supports':
            adj[a].append(b)
            ins[b] += 1
        else:
            challenges[b] += 1
        out.append([a, r['kind'], b])
    cyclic = []
    for i in cs:
        visited = set()
        todo = list(adj[i])
        while todo:
            j = todo.pop()
            if j in visited:
                continue
            visited.add(j)
            todo.extend(adj[j])
        if i in visited:
            cyclic.append(i)
    summary = [[i, cs[i], ins[i], challenges[i], 'Yes' if i in cyclic else 'No'] for i in cs]
    return report({'Claims': len(cs), 'Support links': sum(ins.values()), 'Challenge links': sum(challenges.values()), 'Circular support nodes': len(cyclic)}, [('Claim review', ['ID', 'Statement', 'Incoming support', 'Incoming challenge', 'Circular support'], summary), ('Explicit links', ['Source', 'Kind', 'Target'], out)], ['Links are user-provided reasoning annotations. Counts do not establish truth.'])

def span_review(d):
    obj(d, ['text', 'annotations'])
    t = txt(d['text'], 12000, True)
    seen = []
    spans = []
    for a in rows(d['annotations'], 60):
        obj(a, ['id', 'start', 'end', 'label'])
        i = ident(a['id'])
        seen.append(i)
        start, end = (integer(a['start'], 0, len(t)), integer(a['end'], 0, len(t)))
        if start >= end:
            raise InputError('Annotation must use a non-empty [start,end) span')
        spans.append((i, start, end, txt(a['label'], 80)))
    unique_ids(seen)
    pairs = []
    for j, (i, a, b, l) in enumerate(spans):
        for k, c, e, m in spans[j + 1:]:
            n = max(0, min(b, e) - max(a, c))
            if n:
                pairs.append([i, k, n, 'Same label' if l == m else 'Different labels'])
    merged = []
    for _, a, b, _ in sorted(spans, key=lambda s: s[1]):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return report({'Annotations': len(spans), 'Overlapping pairs': len(pairs), 'Unique covered characters': sum((b - a for a, b in merged))}, [('Spans', ['ID', 'Start', 'End', 'Label', 'Excerpt'], [[i, a, b, l, t[a:b][:200]] for i, a, b, l in spans]), ('Overlap review', ['First', 'Second', 'Overlap chars', 'Label comparison'], pairs)], ['Offsets are zero-based Unicode code points, end-exclusive. No semantic annotation judgment.'])

def method_matrix(d):
    obj(d, ['questions', 'measures', 'links'])
    qs = {}
    ms = {}
    for q in rows(d['questions']):
        obj(q, ['id', 'question'])
        i = ident(q['id'])
        if i in qs:
            raise InputError('Duplicate question ID')
        qs[i] = txt(q['question'])
    for m in rows(d['measures']):
        obj(m, ['id', 'measure', 'method', 'source'])
        i = ident(m['id'])
        if i in ms:
            raise InputError('Duplicate measure ID')
        ms[i] = [txt(m['measure']), txt(m['method'], 120, True), txt(m['source'], 120, True)]
    seen = set()
    out = []
    coverage = Counter()
    used = set()
    for link in rows(d['links'], 100):
        obj(link, ['question', 'measure'])
        q, m = (ident(link['question']), ident(link['measure']))
        if q not in qs or m not in ms:
            raise InputError('Link references unknown question or measure')
        if (q, m) in seen:
            raise InputError('Duplicate link')
        seen.add((q, m))
        used.add(m)
        measure, method, source = ms[m]
        complete = bool(method.strip() and source.strip())
        if complete:
            coverage[q] += 1
        out.append([q, m, measure, method, source, 'Documented' if complete else 'Missing method/source'])
    summary = [[q, qs[q], coverage[q], 'Mapped' if coverage[q] else 'Needs documentation'] for q in qs]
    return report({'Questions': len(qs), 'Documented question coverage': sum((coverage[q] > 0 for q in qs)), 'Unlinked measures': len(set(ms) - used)}, [('Research question coverage', ['Question ID', 'Question', 'Documented measures', 'Status'], summary), ('Measurement links', ['Question', 'ID', 'Measure', 'Method', 'Source', 'Review'], out)], ['Only completeness of explicit mappings is assessed, not validity, causality or research quality.'])
ENGINES = {'credit-equiv': credit_equiv, 'argument-lattice': argument_lattice, 'span-review': span_review, 'method-matrix': method_matrix}
