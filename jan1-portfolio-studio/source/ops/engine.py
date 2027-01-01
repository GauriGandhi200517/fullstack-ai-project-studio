"""Bounded deterministic operations scenario engines; synthetic data only."""
import math
import re
from collections import defaultdict
from statistics import NormalDist

class Invalid(ValueError):
    pass

def number(v, label, lo=0, hi=1000000, integer=False):
    if type(v) not in (int, float) or not math.isfinite(v) or (not lo <= v <= hi) or (integer and int(v) != v):
        raise Invalid(f"{label}: expected {('integer' if integer else 'number')} between {lo} and {hi}.")
    return int(v) if integer else float(v)

def label(v, field):
    if not isinstance(v, str) or not 1 <= len(v.strip()) <= 80 or any((ord(c) < 32 for c in v)):
        raise Invalid(f'{field}: expected nonempty text up to 80 characters.')
    return v.strip()

def exact(d, keys, name):
    if type(d) != dict or set(d) != set(keys):
        raise Invalid(f"{name}: expected fields {', '.join(keys)}.")
    return d

def rows(v, keys, name, minimum=1):
    if not isinstance(v, list) or not minimum <= len(v) <= 200:
        raise Invalid(f'{name}: expected {minimum}–200 rows.')
    return [exact(r, keys, f'{name} row {i + 1}') for i, r in enumerate(v)]

def unique(items, key):
    if len(items) != len(set((r[key] for r in items))):
        raise Invalid(f'Duplicate {key} values are not allowed.')

def report(summary, cols, result, note):
    return {'summary': summary, 'columns': cols, 'rows': result, 'note': note}

def staffing(d):
    exact(d, ['arrivals', 'service_minutes', 'target_seconds', 'target_percent', 'max_agents'], 'scenario')
    arrivals = number(d['arrivals'], 'Arrivals per hour', 0, 10000)
    service = number(d['service_minutes'], 'Mean service minutes', 0.1, 120)
    target = number(d['target_seconds'], 'Target response seconds', 0, 600)
    pct = number(d['target_percent'], 'Target service %', 0, 100) / 100
    cap = number(d['max_agents'], 'Maximum agents', 1, 200, True)
    mu = 60 / service
    offered = arrivals / mu
    result = []
    B = 1.0
    chosen = None
    for n in range(1, cap + 1):
        B = offered * B / (n + offered * B)
        if n <= offered:
            result.append([n, round(100 * offered / n, 2), 'Unstable', '—', '—'])
            continue
        rho = offered / n
        C = B / (1 - rho + rho * B)
        mean = 60 * C / (n * mu - arrivals)
        achieved = 1 - C * math.exp(-(n * mu - arrivals) * target / 3600)
        result.append([n, round(100 * rho, 2), round(100 * C, 4), round(mean, 4), round(100 * achieved, 4)])
        if chosen is None and achieved >= pct - 1e-12:
            chosen = n
    return report({'Offered load (Erlangs)': round(offered, 3), 'First stable count': math.floor(offered) + 1, 'Minimum in tested range': chosen if chosen is not None else 'Not reached', 'Target service %': round(pct * 100, 2)}, ['Agents', 'Utilization %', 'Wait probability %', 'Mean wait min', 'Within target %'], result, 'Erlang C M/M/c stationary queue assumptions: Poisson arrivals, exponential service, identical agents, infinite queue, no abandonment. Scenario exploration only, not staffing instruction.')

def containers(d):
    exact(d, ['as_of_day', 'events'], 'scenario')
    today = number(d['as_of_day'], 'Observation day', 0, 36500, True)
    events = []
    for i, r in enumerate(rows(d['events'], ['container', 'day', 'event'], 'Events')):
        kind = r['event']
        if kind not in ('checkout', 'return'):
            raise Invalid('Event must be checkout or return.')
        events.append((number(r['day'], 'Event day', 0, today, True), i, label(r['container'], 'Container'), kind))
    states = {}
    cycles = []
    errors = 0
    for day, i, name, kind in sorted(events):
        current = states.setdefault(name, {'open': None, 'cycles': 0, 'days': 0, 'errors': 0})
        if kind == 'checkout' and current['open'] is None:
            current['open'] = day
        elif kind == 'return' and current['open'] is not None:
            duration = day - current['open']
            current['cycles'] += 1
            current['days'] += duration
            cycles.append(duration)
            current['open'] = None
        else:
            current['errors'] += 1
            errors += 1
    result = []
    for name, state in sorted(states.items()):
        result.append([name, state['cycles'], round(state['days'] / state['cycles'], 2) if state['cycles'] else '—', 'Available' if state['open'] is None else 'Out', today - state['open'] if state['open'] is not None else '—', state['errors']])
    return report({'Container IDs': len(states), 'Completed cycles': len(cycles), 'Average completed days': round(sum(cycles) / len(cycles), 2) if cycles else '—', 'Currently checked out': sum((s['open'] is not None for s in states.values())), 'Transition errors': errors}, ['Container ID', 'Completed cycles', 'Mean duration days', 'State', 'Open cycle age days', 'Invalid transitions'], result, 'Fictional circulation event stream; stable same-day input order. Duplicate checkout or unmatched return flags are ignored, not silently repaired. No custody/location or external tracking.')

def slots(d):
    exact(d, ['items', 'slots'], 'scenario')
    items = []
    bays = []
    for r in rows(d['items'], ['sku', 'zone', 'daily_picks', 'required_capacity'], 'Items'):
        items.append({'sku': label(r['sku'], 'SKU'), 'zone': label(r['zone'], 'Zone'), 'daily_picks': number(r['daily_picks'], 'Daily picks', 0, 10000), 'required_capacity': number(r['required_capacity'], 'Required capacity', 1, 1000000)})
    for r in rows(d['slots'], ['slot', 'zone', 'distance', 'capacity'], 'Slots'):
        bays.append({'slot': label(r['slot'], 'Slot'), 'zone': label(r['zone'], 'Zone'), 'distance': number(r['distance'], 'Declared one-way distance', 0, 10000), 'capacity': number(r['capacity'], 'Capacity', 1, 1000000)})
    unique(items, 'sku')
    unique(bays, 'slot')
    result = []
    total = 0.0
    n = 0
    for item in sorted(items, key=lambda x: (-x['daily_picks'], x['sku'])):
        compatible = [r for r in bays if r['zone'] == item['zone'] and r['capacity'] >= item['required_capacity']]
        bay = min(compatible, key=lambda x: (x['distance'], x['capacity'], x['slot'])) if compatible else None
        if bay:
            bays.remove(bay)
            cost = 2 * bay['distance'] * item['daily_picks']
            total += cost
            n += 1
            result.append([item['sku'], item['zone'], item['daily_picks'], bay['slot'], bay['distance'], round(cost, 2)])
        else:
            result.append([item['sku'], item['zone'], item['daily_picks'], 'Unassigned', '—', '—'])
    return report({'Items': len(items), 'Assigned': n, 'Unassigned': len(items) - n, 'Expected round-trip distance/day': round(total, 2)}, ['SKU', 'Required zone', 'Daily picks', 'Assigned slot', 'One-way distance', 'Weighted round-trip distance/day'], result, 'Greedy frequency-first placement into the nearest compatible unoccupied slot. Declared distance is an abstract proxy, no route planning or guarantee of global optimum; no operational instructions.')

def casepacks(d):
    exact(d, ['items'], 'scenario')
    items = []
    for r in rows(d['items'], ['sku', 'each_units', 'each_per_case', 'cases_per_pallet'], 'Items'):
        items.append({'sku': label(r['sku'], 'SKU'), 'each_units': number(r['each_units'], 'Required individual units', 0, 1000000, True), 'each_per_case': number(r['each_per_case'], 'Each per case', 1, 1000000, True), 'cases_per_pallet': number(r['cases_per_pallet'], 'Cases per pallet', 1, 1000000, True)})
    unique(items, 'sku')
    result = []
    overcase = overpallet = 0
    total = 0
    for r in items:
        units = r['each_units']
        epc = r['each_per_case']
        cpp = r['cases_per_pallet']
        p, rem = divmod(units, epc * cpp)
        c, e = divmod(rem, epc)
        c_over = -units % epc
        p_over = -units % (epc * cpp)
        overcase += c_over
        overpallet += p_over
        total += units
        result.append([r['sku'], units, p, c, e, c_over, p_over])
    return report({'SKUs': len(items), 'Requested each total': total, 'Case-only overpack units': overcase, 'Pallet-only overpack units': overpallet}, ['SKU', 'Each units', 'Full pallets', 'Residual full cases', 'Residual loose each', 'Case rounding extra', 'Pallet rounding extra'], result, 'Integer unit-of-measure conversion from declared counts only; case-only and pallet-only extra compare independent rounded purchasing scenarios. Not a physical fit, weight or loading calculation.')
ENGINES = {'container-loop': containers, 'queue-crew': staffing, 'slot-rank': slots, 'case-pack-ledger': casepacks}
