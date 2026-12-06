import csv
import json
import math
import re
import sys
from pathlib import Path
from wordfreq import zipf_frequency
HERE = Path(__file__).parent
MIN_WORDS = 50
MIN_KNOWN = 17
LO, HI = (61, 175)
LABELS = [(145, 'exceptionally gifted'), (130, 'genius'), (115, 'high intelligence'), (101, 'above average'), (85, 'average'), (0, 'below average')]

def _load():
    aoa, conc = ({}, {})
    for r in csv.DictReader(open(HERE / 'aoa.csv', encoding='utf-8', errors='ignore')):
        try:
            aoa[r['Word'].lower()] = float(r['AoA_Kup_lem'])
        except ValueError:
            pass
    for i, line in enumerate(open(HERE / 'conc.txt', encoding='utf-8', errors='ignore')):
        p = line.split('\t')
        if i and len(p) > 2:
            try:
                conc[p[0].lower()] = float(p[2])
            except ValueError:
                pass
    return (aoa, conc, json.load(open(HERE / 'model.json')))
AOA, CONC, MODEL = _load()

def _toks(t):
    return re.findall('[a-z]+', t.lower())

def _syl(w):
    n = len(re.findall('[aeiouy]+', w))
    if w.endswith('e') and (not w.endswith(('le', 'ee'))) and (n > 1):
        n -= 1
    return max(1, n)

def _mean(v):
    return sum(v) / len(v) if v else 0.0

def _std(v):
    if not v:
        return 0.0
    m = _mean(v)
    return math.sqrt(sum(((x - m) ** 2 for x in v)) / len(v))

def _features(u):
    ao = [AOA[w] for w in u if w in AOA]
    co = [CONC[w] for w in u if w in CONC]
    z = [f for f in (zipf_frequency(w, 'en') for w in u) if f > 0]
    sy = [_syl(w) for w in u]
    ln = [len(w) for w in u]
    return [_mean(ao), _std(ao), _mean(co), _std(co), _mean(z), _std(z), _mean(sy), _mean([x >= 3 for x in sy]), _mean(ln), _std(ln), len(ao) / len(u), _mean([x >= 10 for x in ao]), _mean([x >= 12 for x in ao]), _mean([x < 6 for x in ao]), math.log(len(u)), _mean([x < 3 for x in z]), _mean([x >= 5.5 for x in z])]

def estimate(text):
    a = _toks(text)
    if len(a) < MIN_WORDS:
        return 'Text too short for IQ estimation'
    u = sorted(set(a))
    if sum((w in AOA for w in u)) < MIN_KNOWN:
        return 'Not enough data or not enough variance to estimate IQ'
    f = _features(u)
    w, mu, sd = (MODEL['w'], MODEL['mu'], MODEL['sd'])
    iq = w[0] + sum((wi * (fi - m) / s for wi, fi, m, s in zip(w[1:], f, mu, sd)))
    iq = int(round(min(HI, max(LO, iq))))
    label = next((name for cut, name in LABELS if iq >= cut))
    return f'Estimated IQ: {iq} ({label})'
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('usage: python %s <text|file>' % sys.argv[0])
        sys.exit(1)
    arg = ' '.join(sys.argv[1:])
    p = Path(arg)
    print(estimate(p.read_text(encoding='utf-8') if p.is_file() else arg))
