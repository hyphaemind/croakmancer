"""Fit one exponential tilt per SDK simulation criterion, then publish exact integer quotas."""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from tempfile import NamedTemporaryFile


def rational(x) -> Fraction:
    return Fraction(str(x))


def tilt(values: list[int], counts: list[int], target: float, options: dict) -> tuple[list[float], float]:
    """Bucket probabilities and theta. Payouts and target in hundredths, tilt statistic in base bets."""
    x = [p / 100 for p in values]
    kind = options.get('tilt', 'linear')
    if kind == 'linear':
        t = x  # exponential family of the constrained statistic: minimum KL relative to book counts
    elif kind == 'log':
        t = [math.log1p(v) for v in x]
    elif kind == 'capped' and options.get('cap', 0) > 0:
        t = [min(v, options['cap']) for v in x]
    else:
        raise ValueError(f'invalid natural tilt settings: {options}')

    def evaluate(theta):
        shift = t[-1] if theta > 0 else t[0]
        weights = [n * math.exp(theta * (v - shift)) for n, v in zip(counts, t)]
        total = math.fsum(weights)
        return weights, total, math.fsum(p*w for p, w in zip(values, weights)) / total

    weights, total, mean = evaluate(0)
    theta = 0.0
    if mean != target:
        # With a capped statistic the upper limiting mean may be below the maximum payout.
        if t[-1] == t[0] or not values[0] < target < values[-1]:
            raise ValueError(f'cannot tilt positive weights to mean {target/100:g}x')
        sign = 1 if mean < target else -1
        hi = 1 / (t[-1] - t[0])
        for _ in range(100):
            if sign * (evaluate(sign * hi)[2] - target) >= 0:
                break
            hi *= 2
        else:
            raise ValueError(f'{kind} tilt cannot reach {target/100:g}x')
        lo = 0.0
        for _ in range(64):
            mid = (lo + hi) / 2
            if sign * (evaluate(sign * mid)[2] - target) < 0:
                lo = mid
            else:
                hi = mid
        theta = sign * (lo + hi) / 2
        weights, total, _ = evaluate(theta)
    return [w/total for w in weights], theta


def repair(values, weights, error):
    """An integer transfer between adjacent buckets changes the moment by their gap, not the mass.

    Build a gcd basis of gaps, then back-substitute small signed coefficients (modular inverse).
    Usually the smallest gap spans the whole payout lattice and only one transfer is needed.
    """
    gaps = sorted((b-a, i) for i, (a, b) in enumerate(pairwise(values)))
    gcd = 0
    basis = []
    for gap, i in gaps:
        new = math.gcd(gcd, gap)
        if new != gcd:
            basis.append((i, gap, gcd, new))
            gcd = new
    if not error:
        return
    if not gcd or error % gcd:
        raise ValueError('requested moment outside integer payout lattice')
    for i, gap, previous, g in reversed(basis):
        if previous:
            mod = previous // g
            change = ((error // g) * pow(gap // g, -1, mod)) % mod
            if 2 * change > mod:
                change -= mod
        else:
            change = error // gap
        weights[i] -= change
        weights[i+1] += change
        error -= change * gap


def apportion(values: list[int], counts: list[int], mass: int, moment: int, options: dict):
    """Reserve one unit per book, fit remaining mass, round buckets, repair the first moment."""
    budget = mass - sum(counts)
    residual = moment - sum(v*n for v, n in zip(values, counts))
    if budget < 0 or (budget == 0 and residual):
        raise ValueError('insufficient mass to keep every book')
    if not budget:
        return counts.copy(), 0.0
    probs, theta = tilt(values, counts, residual / budget, options)
    rounded = [round(p * budget) for p in probs]
    largest = max(range(len(values)), key=rounded.__getitem__)
    rounded[largest] += budget - sum(rounded)
    repair(values, rounded, residual - sum(v*w for v, w in zip(values, rounded)))
    if min(rounded) < 0:
        raise ValueError('integer repair exhausted a payout bucket; choose a less extreme target')
    result = [n+w for n, w in zip(counts, rounded)]
    if sum(result) != mass or sum(v*w for v, w in zip(values, result)) != moment:
        raise ArithmeticError('natural quota postcondition failed')
    return result, theta


def read_groups(library: Path, mode: str, conditions: dict):
    """Scalar search takes precedence over origin: incidental cap hits share the cap budget."""
    fixed = {}
    groups = {name: defaultdict(list) for name in conditions}
    for name, cond in conditions.items():
        if (value := cond.get('search')) is not None:
            if not isinstance(value, (int, float)) or rational(value)*100 in fixed:
                raise ValueError('natural search requires a distinct exact payout; omit it for SDK criteria')
            fixed[rational(value)*100] = name
    src = library / 'lookup_tables'
    payouts = []
    with (src / f'lookUpTable_{mode}.csv').open() as raw, (src / f'lookUpTableSegmented_{mode}.csv').open() as seg:
        for row, tag in zip(csv.reader(raw), csv.reader(seg), strict=True):
            i, _, p = map(int, row)
            if i != len(payouts) or int(tag[0]) != i or p < 0:
                raise ValueError(f'raw/segmented lookup ID or payout invalid at row {len(payouts)}')
            key = fixed.get(p, tag[1])
            if key not in groups or (key == tag[1] and conditions[key].get('search') is not None and p not in fixed):
                raise ValueError(f'book {i} does not match any configured criterion')
            groups[key][p].append(i)
            payouts.append(p)
    if not all(groups.values()):
        raise ValueError('natural criterion matched no books')
    return groups, payouts


def run_mode(library: Path, mode: str, spec: dict, rtp) -> dict:
    opt = spec['optimization']
    conditions = opt['conditions']
    options = opt.get('natural', {})
    cost = rational(spec['cost'])
    groups, payouts = read_groups(library, mode, conditions)
    # moments are contributions in integer payout units per unit of total mode weight.
    moments = {k: rational(c['rtp']) * cost * 100 for k, c in conditions.items()}
    if min(moments.values()) < 0 or sum(moments.values()) != rational(rtp)*cost*100:
        raise ValueError('criteria RTP contributions must sum exactly to the mode RTP')
    shares = {}
    for k, c in conditions.items():
        if c.get('hr') not in ('x', None):
            shares[k] = 1 / rational(c['hr'])
        elif c.get('av_win'):
            shares[k] = moments[k] / (100*rational(c['av_win']))
    remaining = conditions.keys() - shares.keys()
    if len(remaining) == 1:
        shares[remaining.pop()] = 1 - sum(shares.values())
    if remaining or sum(shares.values()) != 1 or min(shares.values()) <= 0:
        raise ValueError('need positive criteria shares, with at most one residual share')

    # Pick a common integer scale near the SDK's 2**50. Each group must have integral mass
    # and moment, with moment congruent to mass * min_payout modulo its payout lattice.
    unit = 1
    for k, buckets in groups.items():
        low = min(buckets)
        gap = math.gcd(*(p-low for p in buckets)) or 1
        unit = math.lcm(unit, shares[k].denominator, ((moments[k]-low*shares[k])/gap).denominator)
        if (av := conditions[k].get('av_win')) is not None and shares[k]*rational(av)*100 != moments[k]:
            raise ValueError(f'{k}: inconsistent average win and hit rate')
    if unit > 2**50:
        raise ValueError('exact quotas exceed supported lookup scale')
    total = (2**50 // unit)*unit
    weights = [0]*len(payouts)
    report = {}
    for k, buckets in groups.items():
        values = sorted(buckets)
        counts = [len(buckets[v]) for v in values]
        settings = options.get('criteria', {}).get(k, {})
        mass, moment = int(total*shares[k]), int(total*moments[k])
        amounts, theta = apportion(values, counts, mass, moment, settings)
        for v, n, amount in zip(values, counts, amounts):
            each, extra = divmod(amount, n)
            for j, i in enumerate(buckets[v]):
                weights[i] = each + (j < extra)
        report[k] = dict(books=sum(counts), weight=mass, payout_moment=moment,
                         share=str(shares[k]), tilt=settings.get('tilt', 'linear'), theta=theta)
    if min(weights) < 1 or sum(weights) != total or sum(w*p for w, p in zip(weights, payouts)) != total*sum(moments.values()):
        raise ArithmeticError('invalid final lookup')
    dest = library / 'publish_files' / f'lookUpTable_{mode}_0.csv'
    with NamedTemporaryFile(dir=dest.parent, mode='w', encoding='ascii', newline='\n', delete=False) as tmp:
        tmp.writelines(f'{i},{w},{p}\n' for i, (w,p) in enumerate(zip(weights, payouts)))
    Path(tmp.name).replace(dest)
    return dict(mode=mode, strategy='natural', total_weight=total, rtp=str(rational(rtp)), criteria=report)
