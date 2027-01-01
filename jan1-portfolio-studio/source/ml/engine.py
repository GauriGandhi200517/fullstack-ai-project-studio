"""Small deterministic learning/analytics workflows; all data supplied by the user."""
import math, itertools, statistics
from collections import Counter

class ValidationError(ValueError):
    pass

def need(c, m):
    if not c:
        raise ValidationError(m)

def number(x, lo=-1000000.0, hi=1000000.0):
    need(type(x) in (int, float) and lo <= x <= hi and math.isfinite(x), f'Expected a finite number between {lo} and {hi}.')
    return float(x)

def array(x, lo=1, hi=128):
    need(isinstance(x, list) and lo <= len(x) <= hi, f'Expected a list containing {lo}–{hi} items.')
    return x

def label(x):
    need(isinstance(x, str) and 0 < len(x.strip()) <= 48, 'Labels must be nonempty, at most 48 characters.')
    return x.strip()

def object_fields(x, keys):
    need(isinstance(x, dict) and set(x) == set(keys), 'Expected exactly these fields: ' + ', '.join(keys))
    return x

def table(columns, rows):
    return {'columns': columns, 'rows': rows}

def fmt(x):
    return round(x, 6)

def report(metrics, columns, rows, note, chart=None):
    return {'metrics': metrics, 'table': table(columns, rows), 'note': note, 'chart': chart or []}

def cost_matrix(d):
    object_fields(d, ['classes', 'costs', 'predictions'])
    f = [label(x) for x in array(d['classes'], 2, 12)]
    n = len(f)
    need(len(set(f)) == n, 'Class names must be unique.')
    costs = array(d['costs'], n, n)
    mat = [[number(v, 0, 100000) for v in array(row, n, n)] for row in costs]
    rows = []
    total = 0
    chosen = Counter()
    seen = set()
    for r in array(d['predictions'], 1, 100):
        object_fields(r, ['item', 'probabilities'])
        name = label(r['item'])
        need(name not in seen, 'Item labels must be unique.')
        seen.add(name)
        p = [number(v, 0, 1) for v in array(r['probabilities'], n, n)]
        need(abs(sum(p) - 1) < 1e-06, 'Probabilities must sum to one.')
        cost = [sum((p[i] * mat[i][j] for i in range(n))) for j in range(n)]
        best = min(range(n), key=lambda j: cost[j])
        most = max(range(n), key=lambda j: p[j])
        chosen[f[best]] += 1
        total += cost[most] - cost[best]
        rows.append([name, f[most], f[best], fmt(cost[most]), fmt(cost[best]), fmt(cost[most] - cost[best])])
    return report({'Items': len(rows), 'Different decision count': sum((r[1] != r[2] for r in rows)), 'Total expected cost avoided': fmt(total)}, ['Item', 'Most likely class', 'Minimum cost action', 'Argmax cost', 'Minimum cost', 'Expected saving'], rows, 'Expected loss uses rows as actual classes and columns as actions. It assumes calibrated probabilities and supplied costs; it does not estimate true costs or train a classifier.', [[c, chosen[c]] for c in f])

def residual(d):
    object_fields(d, ['observed', 'predicted', 'max_lag'])
    actual = [number(v) for v in array(d['observed'], 4, 128)]
    predicted = [number(v) for v in array(d['predicted'], 4, 128)]
    need(len(actual) == len(predicted), 'Observed and predicted arrays must have equal length.')
    lag = number(d['max_lag'], 1, min(20, len(actual) - 1))
    need(lag.is_integer(), 'Lag must be integer.')
    lag = int(lag)
    e = [a - p for a, p in zip(actual, predicted)]
    mu = statistics.mean(e)
    den = sum(((v - mu) ** 2 for v in e))
    n = len(e)
    ac = [(k, None if den == 0 else fmt(sum(((e[t] - mu) * (e[t - k] - mu) for t in range(k, n))) / den)) for k in range(1, lag + 1)]
    return report({'Mean error': fmt(mu), 'MAE': fmt(statistics.mean(map(abs, e))), 'RMSE': fmt(math.sqrt(statistics.mean((v * v for v in e))))}, ['Lag', 'Sample autocorrelation'], [list(x) for x in ac], 'Centered residual autocorrelation uses the whole-series variance denominator. Null correlation indicates constant residuals; a nonzero lag suggests dependence but is not a formal significance test.', [[f'Lag {k}', v] for k, v in ac if v is not None])

def coalition(d):
    object_fields(d, ['features', 'coalition_scores'])
    f = [label(x) for x in array(d['features'], 1, 5)]
    n = len(f)
    need(len(set(f)) == n, 'Feature names must be unique.')
    scores = d['coalition_scores']
    need(isinstance(scores, dict), 'coalition_scores must be an object keyed by bit masks.')
    masks = [format(x, f'0{n}b') for x in range(2 ** n)]
    need(set(masks) == set(scores), 'Supply every ' + str(n) + '-bit coalition mask, exactly once.')
    scores = {k: number(v) for k, v in scores.items()}
    result = []
    for i, feature in enumerate(f):
        value = 0
        for m in masks:
            if m[i] == '1':
                continue
            k = m.count('1')
            withi = m[:i] + '1' + m[i + 1:]
            w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
            value += w * (scores[withi] - scores[m])
        result.append([feature, fmt(value)])
    base = scores['0' * n]
    full = scores['1' * n]
    return report({'Baseline score': fmt(base), 'All-feature score': fmt(full), 'Total contribution': fmt(full - base)}, ['Feature', 'Exact Shapley contribution'], result, 'Exact cooperative-game Shapley values for the supplied coalition scores, not SHAP inference on an arbitrary trained model. Score units are preserved.', result)

def softmax(x, t):
    a = [v / t for v in x]
    m = max(a)
    p = [math.exp(v - m) for v in a]
    z = sum(p)
    return [v - m - math.log(z) for v in a]

def pca(d):
    object_fields(d, ['points'])
    pts = []
    for row in array(d['points'], 2, 128):
        need(isinstance(row, list) and len(row) == 2, 'Each point must contain exactly two numeric coordinates.')
        pts.append(tuple((number(x) for x in row)))
    n = len(pts)
    mx = statistics.mean((x for x, y in pts))
    my = statistics.mean((y for x, y in pts))
    center = [(x - mx, y - my) for x, y in pts]
    a = sum((x * x for x, y in center)) / (n - 1)
    b = sum((x * y for x, y in center)) / (n - 1)
    c = sum((y * y for x, y in center)) / (n - 1)
    total = a + c
    need(total > 0, 'At least two points must differ.')
    theta = math.atan2(2 * b, a - c) / 2
    u = math.cos(theta)
    v = math.sin(theta)
    lam = (total + math.hypot(a - c, 2 * b)) / 2
    rows = [[i + 1, fmt(x), fmt(y), fmt(x * u + y * v), fmt(-x * v + y * u)] for i, (x, y) in enumerate(center)]
    return report({'PC1 variance ratio': fmt(min(1, lam / total)), 'PC1 x loading': fmt(u), 'PC1 y loading': fmt(v)}, ['Point', 'Centered x', 'Centered y', 'PC1 score', 'PC2 score'], rows, 'Sample covariance PCA for two numeric dimensions; features are centered, not automatically standardized. Axis orientation is arbitrary for isotropic points.', [[str(i), pc1] for i, x, y, pc1, pc2 in rows])
FUNCTIONS = {'decision-tariff': cost_matrix, 'residual-pulse': residual, 'coalition-credit': coalition, 'axis-rotate': pca}
