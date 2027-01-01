"""Eight independent validated, deterministic design and marketing workflows."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite, log10
from urllib.parse import urlsplit
import re

class ValidationError(ValueError):
    pass

def check(ok, msg):
    if not ok:
        raise ValidationError(msg)

def obj(d, keys):
    check(isinstance(d, dict), 'Expected object')
    check(set(d) == set(keys), 'Expected fields: ' + ', '.join(keys))
    return d

def seq(x, name, limit=200):
    check(isinstance(x, list) and 0 < len(x) <= limit, f'{name} must have 1–{limit} rows')
    return x

def num(x, name, lo=0, hi=100000000.0, integer=False):
    check(type(x) in (int, float) and (not isinstance(x, bool)) and (lo <= x <= hi) and isfinite(x), f'{name} must be between {lo} and {hi}')
    check(not integer or type(x) is int, f'{name} must be integer')
    return x

def txt(x, name, maxlen=300, empty=False):
    check(isinstance(x, str) and len(x) <= maxlen and (empty or bool(x.strip())), f'Invalid {name}')
    return x

def day(s):
    txt(s, 'date', 10)
    check(bool(re.fullmatch('\\d{4}-\\d{2}-\\d{2}', s)), 'Expected YYYY-MM-DD')
    try:
        return date.fromisoformat(s)
    except ValueError:
        raise ValidationError('Invalid calendar date')

def result(summary, columns, rows, notes=()):
    return dict(summary=summary, columns=columns, rows=rows, notes=list(notes))

def print_fold(d):
    obj(d, ['pages', 'signature_pages', 'binding'])
    p = num(d['pages'], 'pages', 1, 512, True)
    s = num(d['signature_pages'], 'signature_pages', 4, 64, True)
    check(s % 4 == 0, 'Signature size must be divisible by four')
    check(d['binding'] in ('left', 'right'), 'Binding must be left or right')
    rows = []
    padded = 0
    for start in range(1, p + 1, s):
        real = min(s, p - start + 1)
        n = (real + 3) // 4 * 4
        padded += n - real

        def page(i):
            return 'Blank' if i >= real else start + i
        for k in range(n // 4):
            front = [page(n - 1 - 2 * k), page(2 * k)]
            back = [page(2 * k + 1), page(n - 2 - 2 * k)]
            if d['binding'] == 'right':
                front.reverse()
                back.reverse()
            rows.append([1 + (start - 1) // s, k + 1, *front, *back])
    return result({'Sheets': len(rows), 'Blank pages': padded, 'Signatures': (p + s - 1) // s}, ['Signature', 'Sheet', 'Front left', 'Front right', 'Back left', 'Back right'], rows, ['For folded saddle-style signatures; check physical duplex orientation with a proof. No creep or press-specific imposition.'])

def raster_press(d):
    obj(d, ['pixel_width', 'pixel_height', 'trim_width_mm', 'trim_height_mm', 'bleed_mm', 'target_dpi'])
    w = num(d['pixel_width'], 'pixel width', 1, 1000000.0, True)
    h = num(d['pixel_height'], 'pixel height', 1, 1000000.0, True)
    tw = num(d['trim_width_mm'], 'trim width', 1, 10000)
    th = num(d['trim_height_mm'], 'trim height', 1, 10000)
    bleed = num(d['bleed_mm'], 'bleed', 0, 100)
    target = num(d['target_dpi'], 'target', 36, 2400)
    need_w = (tw + 2 * bleed) / 25.4
    need_h = (th + 2 * bleed) / 25.4
    from math import ceil
    rows = []
    for label, a, b in [('Original', w, h), ('Rotated 90°', h, w)]:
        dpi = min(a / need_w, b / need_h)
        rows.append([label, round(a / need_w, 1), round(b / need_h, 1), round(dpi, 1), 'Meets target' if dpi >= target else 'Below target'])
    return result({'Full width mm': round(tw + 2 * bleed, 2), 'Full height mm': round(th + 2 * bleed, 2), 'Required width px': ceil(need_w * target), 'Required height px': ceil(need_h * target)}, ['Placement', 'X dpi', 'Y dpi', 'Effective dpi', 'Check'], rows, ['Assumes artwork covers the bleed area; crop/scale or orientation can change resolution. Pixel counts supplied manually.'])

def caption_span(d):
    obj(d, ['max_chars_per_second', 'min_duration_ms', 'max_duration_ms', 'cues'])
    cps = num(d['max_chars_per_second'], 'max characters/sec', 1, 100)
    mn = num(d['min_duration_ms'], 'minimum duration', 0, 60000, True)
    mx = num(d['max_duration_ms'], 'maximum duration', mn + 1, 120000, True)
    rows = []
    endprev = 0
    bad = 0
    cues = seq(d['cues'], 'cues')
    for i, c in enumerate(cues, 1):
        obj(c, ['start_ms', 'end_ms', 'caption'])
        start = num(c['start_ms'], 'start', 0, 86400000, True)
        end = num(c['end_ms'], 'end', start + 1, 86400000, True)
        caption = txt(c['caption'], 'caption', 500)
        dur = end - start
        rate = len(caption.replace('\n', '')) / (dur / 1000)
        flags = []
        if i > 1 and start < endprev:
            flags.append('Overlap')
        if dur < mn or dur > mx:
            flags.append('Duration')
        if rate > cps:
            flags.append('Reading speed')
        if flags:
            bad += 1
        endprev = max(endprev, end)
        rows.append([i, caption, start, end, dur, round(rate, 1), ', '.join(flags) or 'OK'])
    return result({'Cues': len(cues), 'Flagged': bad, 'Track end ms': endprev}, ['Cue', 'Caption', 'Start ms', 'End ms', 'Duration ms', 'Chars/s', 'Review'], rows, ['Unicode code points excluding newline, not grapheme clusters. Thresholds are reviewer-selected, not automatic accessibility certification.'])

def brand_lexicon(d):
    obj(d, ['variants', 'terms'])
    variants = []
    names = set()
    for v in seq(d['variants'], 'variants', 30):
        obj(v, ['name', 'copy'])
        name = txt(v['name'], 'variant', 80)
        check(name not in names, 'Duplicate variant')
        names.add(name)
        variants.append((name, txt(v['copy'], 'copy', 4000, True)))
    rows = []
    total = 0
    for rule in seq(d['terms'], 'terms', 30):
        obj(rule, ['deprecated', 'preferred'])
        old = txt(rule['deprecated'], 'deprecated term', 100)
        new = txt(rule['preferred'], 'preferred term', 100)
        check(old.casefold() != new.casefold(), 'Deprecated/preferred terms must differ')
        patt = re.compile('(?<!\\w)' + re.escape(old) + '(?!\\w)', re.IGNORECASE)
        for name, copy in variants:
            hits = len(patt.findall(copy))
            total += hits
            rows.append([name, old, new, hits, 'Review' if hits else 'No hits'])
    return result({'Variants': len(variants), 'Review hits': total, 'Rules checked': len(rows)}, ['Variant', 'Deprecated term', 'Preferred term', 'Hits', 'Check'], rows, ['Literal case-insensitive whole-phrase matches only. Suggestions are manually provided; this does not rewrite or validate meaning.'])
ENGINES = {'printfold': print_fold, 'rasterpress': raster_press, 'captionspan': caption_span, 'brandlexicon': brand_lexicon}

def analyze(slug, payload):
    check(slug in ENGINES, 'Unknown workflow')
    return ENGINES[slug](payload)
