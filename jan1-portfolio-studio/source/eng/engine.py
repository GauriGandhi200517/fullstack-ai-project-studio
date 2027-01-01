"""Pure, bounded synthetic-input engineering analyses; does not execute code, SQL, queries or schedules."""
import fnmatch, math, re
from collections import Counter

class Invalid(ValueError):
    pass

def need(x, typ, label):
    if not isinstance(x, typ) or (typ in (int, float) and isinstance(x, bool)):
        raise Invalid(f'{label} must be {typ.__name__}')
    return x

def arr(x, label, n=60):
    need(x, list, label)
    if len(x) > n:
        raise Invalid(f'{label}: maximum {n} entries')
    return x

def obj(x, label):
    return need(x, dict, label)

def s(x, label, n=120):
    need(x, str, label)
    if not x or len(x) > n or any((ord(c) < 32 for c in x)):
        raise Invalid(f'{label}: use 1–{n} printable characters')
    return x

def integer(x, label, lo=0, hi=100000):
    need(x, int, label)
    if not lo <= x <= hi:
        raise Invalid(f'{label}: range {lo}–{hi}')
    return x

def number(x, label, lo=-1e+100, hi=1e+100):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or (not lo <= x <= hi):
        raise Invalid(f'{label}: invalid number or out of range')
    return float(x)

def unique(seq, label):
    if len(set(seq)) != len(seq):
        raise Invalid(f'{label}: duplicate values')
    return seq

def report(summary, headers, rows, notes):
    return dict(summary=summary, columns=headers, rows=rows, notes=notes)

def pagechain(p):
    pages = arr(p.get('pages'), 'pages', 30)
    expected = unique([s(x, 'expected ID') for x in arr(p.get('expected_ids'), 'expected IDs', 500)], 'expected IDs')
    cursor = None
    seen = set()
    dup = Counter()
    issues = []
    rows = []
    for i, page in enumerate(pages, 1):
        page = obj(page, 'page')
        inc = page.get('cursor')
        out = page.get('next_cursor')
        if inc is not None:
            s(inc, 'cursor')
        if out is not None:
            s(out, 'next_cursor')
        ids = [s(x, 'record ID') for x in arr(page.get('ids'), 'ids', 100)]
        flags = []
        if i > 1 and cursor is None:
            flags.append('Page after terminal cursor')
        if inc != cursor:
            flags.append('Cursor mismatch')
        if inc in seen:
            flags.append('Cursor reused')
        seen.add(inc)
        if out is not None and out in seen:
            flags.append('Next cursor loops')
        for rid in ids:
            dup[rid] += 1
        rows.append([i, inc if inc is not None else '(start)', out if out is not None else '(end)', len(ids), '; '.join(flags) or 'OK'])
        issues.extend(flags)
        cursor = out
    missing = [i for i in expected if not dup[i]]
    unexpected = [i for i in dup if i not in expected]
    repeated = [i for i, c in dup.items() if c > 1]
    if not pages or cursor is not None:
        issues.append('Capture incomplete: terminal page not reached')
    return report({'Captured records': sum(dup.values()), 'Unique records': len(dup), 'Missing IDs': len(missing), 'Repeated IDs': len(repeated), 'Unexpected IDs': len(unexpected), 'Cursor issues': len(issues)}, ['Page', 'Request cursor', 'Next cursor', 'Records', 'Check'], rows, ['Missing: ' + ', '.join(missing or ['none']), 'Repeated: ' + ', '.join(repeated or ['none']), 'Unexpected: ' + ', '.join(unexpected or ['none']), *issues, 'Audits supplied captures only; makes no network requests.'])

def structlayout(p):
    fields = arr(p.get('fields'), 'fields', 60)
    names = []
    max_align = 1
    offset = 0
    padding = 0
    packed = need(p.get('packed', False), bool, 'packed')
    rows = []
    for f in fields:
        f = obj(f, 'field')
        name = s(f.get('name'), 'name')
        names.append(name)
        size = integer(f.get('size_bytes'), 'size', 1, 1024)
        alignment = integer(f.get('alignment_bytes'), 'alignment', 1, 128)
        if alignment & alignment - 1:
            raise Invalid('Alignment must be a power of two')
        if packed:
            alignment = 1
        max_align = max(max_align, alignment)
        pad = -offset % alignment
        padding += pad
        offset += pad
        rows.append([name, size, alignment, pad, offset, offset + size])
        offset += size
    unique(names, 'field names')
    tail = -offset % max_align
    padding += tail
    total = offset + tail
    return report({'Struct size bytes': total, 'Padding bytes': padding, 'Alignment bytes': max_align, 'Tail padding bytes': tail}, ['Field', 'Size bytes', 'Alignment bytes', 'Pad before', 'Offset', 'End offset'], rows, ['Illustrative sequential layout with explicitly supplied field size/alignment. Packed mode sets alignment to 1.', 'Not a compiler ABI guarantee; excludes bit-fields, unions and platform-specific rules.'])

def querydepth(p):
    root = arr(p.get('selections'), 'selections', 40)
    cap = integer(p.get('cost_budget'), 'cost budget', 1, 10000000)
    rows = []
    count = 0
    maxdepth = 0
    total = 0

    def walk(nodes, parent='', mult=1, depth=1):
        nonlocal count, maxdepth, total
        if depth > 8:
            raise Invalid('Maximum field nesting 8')
        for n in nodes:
            n = obj(n, 'field')
            name = s(n.get('field'), 'field', 60)
            if not re.fullmatch('[A-Za-z_][A-Za-z_0-9]*', name):
                raise Invalid('Field name must be an identifier')
            weight = integer(n.get('weight', 1), 'weight', 1, 1000)
            limit = integer(n.get('list_bound', 1), 'list bound', 1, 100)
            children = arr(n.get('children', []), 'children', 40)
            count += 1
            if count > 100:
                raise Invalid('Maximum 100 fields')
            visits = mult * limit
            cost = visits * weight
            if visits > 1000000000 or total + cost > 1000000000:
                raise Invalid('Estimated workload exceeds analysis bound')
            path = f'{parent}.{name}' if parent else name
            total += cost
            maxdepth = max(maxdepth, depth)
            rows.append([path, depth, visits, weight, cost])
            if children:
                walk(children, path, visits, depth + 1)
    walk(root)
    return report({'Estimated cost': total, 'Budget': cap, 'Status': 'Within budget' if total <= cap else 'Over budget', 'Field count': count, 'Maximum depth': maxdepth}, ['Field path', 'Depth', 'Estimated visits', 'Weight', 'Cost'], rows, ['GraphQL-like structured selection estimator; list bounds multiply descendant workload.', 'Does not parse or execute GraphQL or access an endpoint. Weights and list sizes are user-supplied assumptions.'])

def contractdiff(p):
    supported = {'string', 'number', 'integer', 'boolean', 'object', 'array'}

    def fields(x):
        result = {}
        for field in arr(x, 'fields', 80):
            f = obj(field, 'field')
            name = s(f.get('name'), 'name')
            typ = s(f.get('type'), 'type')
            required = need(f.get('required'), bool, 'required')
            nullable = need(f.get('nullable'), bool, 'nullable')
            if typ not in supported or name in result:
                raise Invalid('Unknown type or duplicate field')
            result[name] = (typ, required, nullable)
        return result
    old = fields(p.get('old'))
    new = fields(p.get('new'))
    direction = p.get('direction')
    if direction not in ('response', 'request'):
        raise Invalid('direction must be request or response')
    rows = []
    breaks = 0
    uncertain = 0
    for name in sorted(old.keys() | new.keys()):
        o = old.get(name)
        n = new.get(name)
        flags = []
        status = 'Compatible'
        if o == n:
            continue
        if o is None:
            flags.append('Field added')
            status = 'Breaking' if direction == 'request' and n[1] else 'Review' if direction == 'response' else 'Compatible'
        elif n is None:
            flags.append('Field removed')
            status = 'Breaking' if direction == 'request' or o[1] else 'Review'
        else:
            if o[0] != n[0]:
                flags.append('Type changed')
                status = 'Breaking'
            if o[1] != n[1]:
                flags.append('Required changed')
                if direction == 'request' and n[1] or (direction == 'response' and o[1]):
                    status = 'Breaking'
            if o[2] != n[2]:
                flags.append('Nullability changed')
                if direction == 'request' and (not n[2]) or (direction == 'response' and n[2]):
                    status = 'Breaking'
        breaks += status == 'Breaking'
        uncertain += status == 'Review'

        def show(x):
            return '—' if x is None else f"{x[0]}, {('required' if x[1] else 'optional')}, {('nullable' if x[2] else 'non-null')}"
        rows.append([name, show(o), show(n), '; '.join(flags), status])
    return report({'Changed fields': len(rows), 'Breaking changes': breaks, 'Review changes': uncertain, 'Direction': direction}, ['Field', 'Before', 'After', 'Change', 'Assessment'], rows, ['Conservative flat-field compatibility heuristic. Request checks old clients against new server validation; response checks new server output against old clients.', 'Additional response fields require review for strict decoders; no schema parsing, nested contracts, enum constraints or network calls.'])
ENGINES = {'page-chain': pagechain, 'struct-layout': structlayout, 'query-depth': querydepth, 'contract-diff': contractdiff}

def analyze(slug, data):
    obj(data, 'input')
    if slug not in ENGINES:
        raise Invalid('Unknown workflow')
    return ENGINES[slug](data)
