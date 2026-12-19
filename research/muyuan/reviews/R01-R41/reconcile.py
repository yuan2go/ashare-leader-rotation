"""Review R39/R41 derived files. No model training, price data, or trade simulation."""
import csv
import gzip
from collections import defaultdict
from hashlib import sha256
from math import isclose
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if not __debug__:
    raise RuntimeError("Run without -O to enable integrity checks")


def read(folder, name):
    path = ROOT / folder / name
    hashes = (path.parent / 'SHA256SUMS').read_text(encoding='utf8')
    expected = dict(reversed(line.split()) for line in hashes.splitlines())[name]
    assert sha256(path.read_bytes()).hexdigest() == expected, path
    opener = gzip.open if name.endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def save(name, rows):
    with (HERE / (name + '.csv')).open('w', encoding='utf8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        for row in rows:
            writer.writerow([f'{x:.11g}' if isinstance(x, float) else x for x in row])


def close(a, b):
    assert isclose(float(a), float(b), rel_tol=1e-8, abs_tol=2e-10), (a, b)


def key(row):
    return row['win'], row['code'], row['wave']


def subset(table, win, sample):
    return [r for r in table if r['win'] == win and r['sample'] == sample]


def changes(r):
    return float(r['H']) - float(r['G'])


def category(row):
    h, g = row['Hdate'], row['Gdate']
    if not g:
        return 'only_H' if h else 'neither'
    if not h:
        return 'only_G'
    if h == g:
        close(row['H'], row['G'])
        return 'same'
    return 'H_earlier' if h < g else 'H_later'


def quarter(r):
    return r['start'][:4] + 'Q' + str((int(r['start'][5:7])-1)//3 + 1)


def heavy(r, k):
    return int(float(r[k]) <= -.05)


def report():
    w39 = [r for r in read('R39', 'waves.csv') if r['complete'] == 'True']
    ref39 = [r for r in read('R39', 'performance.csv') if r['includeEdges'] == 'False']
    w41 = read('R41', 'waves.csv')
    ref41 = read('R41', 'summary.csv')
    rows = read('R41', 'predictions.csv.gz')
    assert len(rows) == len({(r['code'], r['date']) for r in rows}) == 3658
    by_wave = defaultdict(list)
    for r in rows:
        if r['complete'] == 'True':
            by_wave[key(r)].append(r)
    assert len(w39) == len(w41) == len(by_wave) == 334
    assert {key(r) for r in w39} == {key(r) for r in w41} == by_wave.keys()
    assert {key(r): r['start'] for r in w39} == {key(r): r['start'] for r in w41}
    first = {}
    for r in w41:
        a = sorted(by_wave[key(r)], key=lambda x: x['date'])
        assert a[0]['date'] == r['start']
        for k in 'OGHXNK':
            for s in ['gain', 'miss', 'up', 'down']:
                close(r[k+s], mean((float(t[k+s])-float(t[s]))**2 for t in a))
            for t in a:
                flag = float(t[k+'gain']) > 0 and float(t[k+'miss']) <= float(t['cap'])
                assert t[k+'alert'] == str(flag)
            z = next((t for t in a if t[k+'alert'] == 'True'), None)
            assert r[k+'date'] == (z['date'] if z else '')
            close(r[k], z['gain'] if z else 0)
            first[key(r), k] = z

    compare = ['win sample model waves sells heavy heavyPerSell perWave perSell worst'.split()]
    decisions = ['win sample action count totalWaves netContribution heavyHminusG'.split()]
    scores = ['win sample model sells predGain realizedGain predMiss realizedMiss pathMissCount'.split()]
    differences = ['win sample waves changed improved worsened HminusG GminusH_MSE GminusH_Brier quarters looMin looMax'.split()]
    jack = ['win sample omittedQuarter wavesRemaining HminusG'.split()]
    for win, sample, n in [('main', 'peers', 248), ('late', 'peers', 70),
                           ('main', 'MY', 11), ('late', 'MY', 5)]:
        w = subset(w41, win, sample)
        assert len(w) == n
        for rnd, table, models, refs in [('R39', w39, 'ABD', ref39), ('R41', w41, 'OGHXNK', ref41)]:
            a = subset(table, win, sample)
            assert len(a) == n
            for k in models:
                ref, = [r for r in subset(refs, win, sample) if r.get('rule', r.get('model')) == k]
                sold = [t for t in a if t[k+'date']]
                results = [float(t[k]) for t in sold]
                losses = sum(heavy(t, k) for t in a)
                assert (int(ref['waves']), int(ref['sold']), int(ref['heavy'])) == (n, len(sold), losses)
                assert all(float(t[k]) == 0 for t in a if not t[k+'date'])
                close(ref['perWave'], sum(results)/n)
                if sold:
                    close(ref.get('perSell', ref.get('perTrade')), mean(results))
                compare.append([win, sample, rnd+'_'+k, n, len(sold), losses,
                                losses/len(sold) if sold else '', sum(results)/n,
                                mean(results) if sold else '', min(results, default='')])
                if rnd == 'R41':
                    for measure, col in [('gain', 'gainMSE'), ('miss', 'Brier'),
                                         ('up', 'upMSE'), ('down', 'downMSE')]:
                        close(ref[col], mean(float(t[k+measure]) for t in a))
                    z = [first[key(t), k] for t in sold]
                    if z:
                        scores.append([win, sample, k, len(z)] +
                                      [mean(float(t[s]) for t in z)
                                       for s in [k+'gain', 'gain', k+'miss', 'miss']] +
                                      [sum(int(t['miss']) for t in z)])
        groups = ('same', 'neither', 'only_H', 'only_G', 'H_earlier', 'H_later')
        for action in groups:
            group = [r for r in w if category(r) == action]
            decisions.append([win, sample, action, len(group), n, sum(map(changes, group))/n,
                              sum(heavy(r, 'H')-heavy(r, 'G') for r in group)])
        close(sum(r[5] for r in decisions[-6:]), mean(map(changes, w)))
        assert sum(r[3] for r in decisions[-6:]) == n
        quarters = sorted(set(map(quarter, w)))
        loo = []
        for q in quarters:
            remaining = [changes(r) for r in w if quarter(r) != q]
            if remaining:
                loo.append(mean(remaining))
                jack.append([win, sample, q, len(remaining), loo[-1]])
        differences.append([win, sample, n, sum(t['Gdate'] != t['Hdate'] for t in w),
                            sum(changes(t) > 0 for t in w), sum(changes(t) < 0 for t in w),
                            mean(map(changes, w)),
                            mean(float(t['Ggain'])-float(t['Hgain']) for t in w),
                            mean(float(t['Gmiss'])-float(t['Hmiss']) for t in w),
                            len(quarters), min(loo, default=''), max(loo, default='')])
    for name, table in [('comparison', compare), ('decisions', decisions), ('predicted_vs_realized', scores),
                        ('differences', differences), ('omit_quarter', jack)]:
        save(name, table)
    print('Verified R39/R41,', len(rows), 'candidates,', sum(map(len, by_wave.values())),
          'rows in', len(by_wave), 'complete waves. All six R41 models reconciled.')


if __name__ == '__main__':
    report()
