"""Deterministic, bounded business calculations. No network or persistence."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
from collections import defaultdict
import re

class ValidationError(ValueError):
    pass

def require(ok, msg):
    if not ok:
        raise ValidationError(msg)

def obj(x, fields, where='input'):
    require(type(x) is dict and set(x) == set(fields), f"{where}: expected fields {', '.join(fields)}")
    return x

def rows(x, where, minimum=1, maximum=100):
    require(type(x) is list and minimum <= len(x) <= maximum, f'{where}: expected {minimum}–{maximum} rows')
    return x

def label(x, where):
    require(type(x) is str and 1 <= len(x) <= 80 and bool(x.strip()) and x.isprintable(), f'{where}: enter 1–80 printable characters')
    return x.strip()

def distinct(vals, where):
    require(len(vals) == len(set(vals)), f'{where}: duplicate identifiers')

def decimal(x, where, minimum='0', maximum='1000000000', places=2):
    require(type(x) in (str, int, float), f'{where}: number required')
    s = str(x)
    require(len(s) <= 32 and bool(re.fullmatch('-?\\d+(?:\\.\\d+)?', s)), f'{where}: plain decimal number required')
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ValidationError(f'{where}: invalid number')
    require(d.is_finite() and Decimal(minimum) <= d <= Decimal(maximum) and (d == d.quantize(Decimal(10) ** (-places))), f'{where}: outside range or too many decimal places')
    return d

def cents(x, where, minimum='0'):
    return int(decimal(x, where, minimum=minimum) * 100)

def integer(x, where, minimum=0, maximum=100):
    require(type(x) is int and minimum <= x <= maximum, f'{where}: expected integer {minimum}–{maximum}')
    return x

def choose(x, allowed, where):
    require(type(x) is str and x in allowed, f"{where}: choose {', '.join(allowed)}")
    return x

def day(x, where):
    require(type(x) is str and bool(re.fullmatch('\\d{4}-\\d\\d-\\d\\d', x)), f'{where}: YYYY-MM-DD required')
    try:
        d = date.fromisoformat(x)
    except ValueError:
        raise ValidationError(f'{where}: invalid date')
    require(1900 <= d.year <= 2200, f'{where}: date outside supported period')
    return d

def money(n):
    return f'{Decimal(n) / 100:,.2f}'

def rounded(n):
    return int(Decimal(n).quantize(Decimal(1), rounding=ROUND_HALF_UP))

def result(summary, columns, data, note):
    return {'summary': summary, 'columns': columns, 'rows': data, 'note': note}

def alloc(total, weights):
    """Largest-remainder exact-cent allocation; stable order breaks equal remainders."""
    require(type(total) is int and total >= 0 and all((type(w) is int and w >= 0 for w in weights)) and (sum(weights) > 0), 'Allocation weights must have a positive total')
    div = sum(weights)
    q = [total * w // div for w in weights]
    remainder = total - sum(q)
    order = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % div), i))
    for i in order[:remainder]:
        q[i] += 1
    return q

def consentledger(x):
    obj(x, ['as_of', 'checks', 'events'])
    asof = day(x['as_of'], 'As-of')
    checks = []
    for i, r in enumerate(rows(x['checks'], 'Checks')):
        obj(r, ['contact', 'purpose'], f'Check {i + 1}')
        checks.append((label(r['contact'], 'Contact'), label(r['purpose'], 'Purpose')))
    distinct(checks, 'Check pairs')
    event_map = defaultdict(list)
    keys = []
    for r in rows(x['events'], 'Events', 0, 100):
        obj(r, ['contact', 'purpose', 'date', 'event', 'evidence'])
        pair = (label(r['contact'], 'Contact'), label(r['purpose'], 'Purpose'))
        d = day(r['date'], 'Event date')
        event = choose(r['event'], ['grant', 'withdraw'], 'Event')
        evidence = label(r['evidence'], 'Evidence reference')
        keys.append((*pair, d))
        if d <= asof:
            event_map[pair].append((d, event, evidence))
    distinct(keys, 'Events per contact, purpose and date')
    out = []
    totals = defaultdict(int)
    for c, p in checks:
        hist = event_map[c, p]
        if not hist:
            status = 'No evidence'
            d = '—'
            ref = '—'
        else:
            when, ev, ref = max(hist)
            status = 'Grant recorded' if ev == 'grant' else 'Withdrawn'
            d = str(when)
        totals[status] += 1
        out.append([c, p, status, d, ref])
    return result({'Grant recorded': totals['Grant recorded'], 'Withdrawn': totals['Withdrawn'], 'No evidence': totals['No evidence']}, ['Contact', 'Purpose', 'Evidence state', 'Latest date', 'Reference'], out, 'Evidence review only, not a legal consent determination or permission to contact anyone.')

def touchpointweight(x):
    obj(x, ['method', 'conversions'])
    method = choose(x['method'], ['first', 'last', 'linear', 'position'], 'Method')
    breakdown = defaultdict(lambda: [0, 0])
    total = 0
    ids = []
    for r in rows(x['conversions'], 'Conversions', 1, 60):
        obj(r, ['id', 'value', 'touches'])
        ids.append(label(r['id'], 'Conversion ID'))
        value = cents(r['value'], 'Conversion value')
        total += value
        t = [label(v, 'Channel') for v in rows(r['touches'], 'Ordered touchpoints', 1, 12)]
        if method == 'first':
            w = [1] + [0] * (len(t) - 1)
        elif method == 'last':
            w = [0] * (len(t) - 1) + [1]
        elif method == 'linear' or len(t) <= 2:
            w = [1] * len(t)
        else:
            w = [2 * (len(t) - 2)] + [1] * (len(t) - 2) + [2 * (len(t) - 2)]
        amounts = alloc(value, w)
        for channel, a in zip(t, amounts):
            breakdown[channel][0] += a
            breakdown[channel][1] += 1
    distinct(ids, 'Conversion IDs')
    out = [[ch, money(a), n] for ch, (a, n) in sorted(breakdown.items(), key=lambda p: (-p[1][0], p[0]))]
    return result({'Conversions': len(ids), 'Conversion value': money(total), 'Allocated value': money(sum((a for a, n in breakdown.values())))}, ['Channel', 'Allocated value', 'Recorded touches'], out, 'Heuristic attribution, not causal measurement. Position-based uses 40% each at first and last, 20% among middle; one/two touches share equally.')

def accountcanopy(x):
    obj(x, ['accounts', 'opportunities'])
    accounts = {}
    for r in rows(x['accounts'], 'Accounts', 1, 80):
        obj(r, ['id', 'parent', 'owner'])
        k = label(r['id'], 'Account ID')
        require(k not in accounts, 'Duplicate account ID')
        p = r['parent']
        require(p is None or type(p) is str, 'Parent must be account ID or null')
        p = label(p, 'Parent ID') if p is not None else None
        owner = label(r['owner'], 'Owner') if r['owner'] is not None else 'Unassigned'
        accounts[k] = (p, owner)
    for k, (p, o) in accounts.items():
        require(p is None or p in accounts, f'Unknown parent for {k}')
    lineage = {}
    for k in accounts:
        path = []
        cur = k
        while cur is not None:
            require(cur not in path, 'Account hierarchy contains a cycle')
            path.append(cur)
            cur = accounts[cur][0]
        lineage[k] = path
    direct = defaultdict(int)
    rolled = defaultdict(int)
    count = defaultdict(int)
    ids = []
    for r in rows(x['opportunities'], 'Opportunities', 0, 100):
        obj(r, ['id', 'account', 'value', 'probability_percent'])
        ids.append(label(r['id'], 'Opportunity ID'))
        a = label(r['account'], 'Account')
        require(a in accounts, 'Opportunity references unknown account')
        v = rounded(Decimal(cents(r['value'], 'Value')) * decimal(r['probability_percent'], 'Probability', maximum='100', places=2) / 100)
        direct[a] += v
        for node in lineage[a]:
            rolled[node] += v
            count[node] += 1
    distinct(ids, 'Opportunity IDs')
    order = sorted(accounts, key=lambda a: tuple(reversed(lineage[a])))
    out = [[a, accounts[a][0] or 'Root', accounts[a][1], len(lineage[a]) - 1, money(direct[a]), money(rolled[a]), count[a]] for a in order]
    return result({'Accounts': len(accounts), 'Weighted total': money(sum(direct.values())), 'Unassigned accounts': sum((o == 'Unassigned' for p, o in accounts.values()))}, ['Account', 'Parent', 'Owner', 'Depth', 'Direct weighted', 'Rolled up', 'Opportunities'], out, 'Synthetic CRM hierarchy planning. Weighted values are arithmetic estimates, not guaranteed revenue. Do not sum roll-up rows together.')

def costcentersplit(x):
    obj(x, ['shared_cost', 'driver', 'centers'])
    pool = cents(x['shared_cost'], 'Shared cost')
    driver = label(x['driver'], 'Driver')
    names = []
    weights = []
    for r in rows(x['centers'], 'Centers'):
        obj(r, ['center', 'units'])
        names.append(label(r['center'], 'Center'))
        weights.append(int(decimal(r['units'], 'Driver units', maximum='1000000', places=3) * 1000))
    distinct(names, 'Centers')
    amounts = alloc(pool, weights)
    totalweight = sum(weights)
    out = [[name, str(Decimal(w) / 1000), f'{Decimal(w) * 100 / totalweight:.2f}%', money(a)] for name, w, a in zip(names, weights, amounts)]
    return result({'Pool': money(pool), 'Allocated': money(sum(amounts)), 'Unallocated': money(pool - sum(amounts))}, ['Cost center', driver, 'Driver share', 'Allocated cost'], out, 'Illustrative driver allocation; largest-remainder rule preserves every cent, with input order breaking equal ties.')
ENGINES = {'consent-ledger': consentledger, 'touchpoint-weight': touchpointweight, 'account-canopy': accountcanopy, 'cost-center-split': costcentersplit}
