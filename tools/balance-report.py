"""Summarize campaign-sim sweeps (tools/campaign-sim.js) into Markdown tables.

    python tools/balance-report.py validation/balance-v2/v2 [--baseline validation/balance-v2/baseline] [--out FILE.md]

Per mission: outcome per strategy (W/L, lives left, active minutes), mixed-strategy Gold by source and spending,
boss time-to-kill, first Fusion wave (fusion strategy) and a target check against the chapter duration range.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET_MIN = {1: (6, 15), 2: (10, 20), 3: (12, 22), 4: (15, 25), 5: (18, 30)}
ORDER = ['beginner', 'low2', 'low2u', 'mixed', 'mixedref', 'star', 'bloom', 'prism', 'upgrade', 'fusion']


def load(folder):
    out = {}
    for f in sorted(Path(folder).glob('*.json')):
        try: j = json.loads(f.read_text(encoding='utf-8'))
        except Exception: continue
        r = j.get('result', j)
        if isinstance(r, dict) and 'failure' in r: continue
        if isinstance(r, dict): r = r.get('results', r.get('runs'))
        # A file counts as a sweep only when it is named after its strategy (skips smoke/partial runs).
        if isinstance(r, list) and r and r[0].get('strategy') == f.stem: out[f.stem] = {x['id']: x for x in r}
    return out


def cell(x):
    return f"{'W' if x['won'] else 'L'} {x['lives']}/{x['startLives']} {x['active'] / 60:.0f}m" if x else '-'


def main():
    args = sys.argv[1:]
    folder = args[0]
    base = args[args.index('--baseline') + 1] if '--baseline' in args else None
    out = args[args.index('--out') + 1] if '--out' in args else None
    S = load(folder); strategies = [s for s in ORDER if s in S] + [s for s in S if s not in ORDER]
    ids = sorted({i for s in S.values() for i in s}, key=lambda i: tuple(map(int, i.split('-'))))
    L = [f'# Balance sweep: `{folder}`', '', '## Outcome per strategy (W/L, lives left / start, active minutes at 1x)', '',
         '| Mission | ' + ' | '.join(strategies) + ' |', '| --- |' + ' --- |' * len(strategies)]
    for i in ids: L.append(f'| {i} | ' + ' | '.join(cell(S[s].get(i)) for s in strategies) + ' |')
    L += ['', '| Strategy | Wins | Missions |', '| --- | ---: | ---: |']
    for s in strategies: L.append(f"| {s} | {sum(x['won'] for x in S[s].values())} | {len(S[s])} |")
    ref = 'mixed' if 'mixed' in S else strategies[0]
    L += ['', f'## Economy and pacing ({ref})', '', '| Mission | Waves | Minutes | Target | Start | Kill | Clear | Final unspent | Towers | Upgrades | Boss kill s |',
          '| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for i in ids:
        x = S[ref].get(i)
        if not x: continue
        lo, hi = TARGET_MIN[int(i[0])]; m = x['active'] / 60
        ok = 'in range' if lo <= m <= hi else ('short' if m < lo else 'long')
        g, sp = x['gold'], x['spend']
        L.append(f"| {i} | {x['waves']} | {m:.1f} | {lo}-{hi} {ok} | {g['start']} | {g['kill']} | {g['clear']} | {g['final']} | {sp['tower']} | {sp['upgrade']} | {(x.get('boss') or {}).get('killSeconds') or '-'} |")
    if 'fusion' in S:
        L += ['', '## Fusion access (fusion strategy)', '', '| Mission | Won | Fusions | First Fusion wave | Evolutions | Fusion spend | Evolution spend | Refinery spend -> income |', '| --- | --- | --- | ---: | --- | ---: | ---: | --- |']
        for i in ids:
            x = S['fusion'].get(i)
            if x: L.append(f"| {i} | {'W' if x['won'] else 'L'} | {', '.join(x['fusions']) or '-'} | {x['firstFusionWave'] or '-'} | {', '.join(map(str, x['evolutions'])) or '-'} | {x['spend']['fusion']} | {x['spend']['evolution']} | {x['spend']['refinery']} -> {x['gold']['refinery']} |")
    if 'mixedref' in S:
        L += ['', '## Refinery return (mixedref)', '', '| Mission | Spent | Produced | Net |', '| --- | ---: | ---: | ---: |']
        for i in ids:
            x = S['mixedref'].get(i)
            if x and x['spend']['refinery']: L.append(f"| {i} | {x['spend']['refinery']} | {x['gold']['refinery']} | {x['gold']['refinery'] - x['spend']['refinery']} |")
    if base:
        B = load(base)
        L += ['', f'## Before / after (`{base}` vs this sweep)', '', '| Strategy | Wins before | Wins after | Avg minutes before | Avg minutes after |', '| --- | ---: | ---: | ---: | ---: |']
        for s in strategies:
            if s in B:
                avg = lambda d: sum(x['active'] for x in d.values()) / 60 / max(1, len(d))
                L.append(f"| {s} | {sum(x['won'] for x in B[s].values())} | {sum(x['won'] for x in S[s].values())} | {avg(B[s]):.1f} | {avg(S[s]):.1f} |")
    text = '\n'.join(L) + '\n'
    if out: Path(out).write_text(text, encoding='utf-8'); print('wrote', out)
    else: print(text)


main()
