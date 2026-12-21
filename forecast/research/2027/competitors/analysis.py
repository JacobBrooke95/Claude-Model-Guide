"""Competitor release dynamics vs Anthropic. Run from this folder:
    python3 analysis.py <path to Epoch eci_scores.csv>
Writes leadership_timeline.csv, merged_competitor_releases.csv, results.json and PNG plots.
Pre-registration is in analysis.md section 0 (written before this ran)."""
import csv, json, re, sys, random, math
from datetime import date, timedelta
from collections import defaultdict, Counter

random.seed(20261221)
HERE = '.'
REPO = '../../../..'
END = date(2026, 12, 21)
START = date(2023, 3, 14)
D = lambda s: date.fromisoformat(s)

# ---------- merge competitor table with proposals ----------
orig = list(csv.DictReader(open(f'{REPO}/forecast/data/competitor_releases.csv')))
prop = list(csv.DictReader(open(f'{HERE}/proposed_competitor_releases.csv')))
LABFIX = {'Google': 'Google DeepMind', 'Mistral': 'Mistral AI'}
merged = [dict(r) for r in orig]
n_corr = n_add = 0
for p in prop:
    if p['note'].startswith('CORRECT'):
        od = re.search(r'row \((\d{4}-\d\d-\d\d)', p['note']).group(1)
        hit = [r for r in merged if r['date'] == od and r['model'] == p['model']]
        assert len(hit) == 1, (od, p['model'], hit)
        hit[0].update(p); n_corr += 1
    else:
        merged.append(dict(p)); n_add += 1
for r in merged:
    r['lab'] = LABFIX.get(r['lab'], r['lab'])
merged.sort(key=lambda r: (r['date'], r['lab']))
with open('merged_competitor_releases.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(orig[0].keys())); w.writeheader(); w.writerows(merged)

anth = list(csv.DictReader(open(f'{REPO}/forecast/data/anthropic_releases.csv')))
A_all = sorted({D(r['date']) for r in anth})
A_ga = sorted({D(r['date']) for r in anth if r['access'] == 'ga'})

# ---------- leadership timeline from Epoch ECI ----------
ORG = {'Meta AI': 'Meta', 'Google': 'Google DeepMind', 'Google DeepMind,Google': 'Google DeepMind',
       'Moonshot': 'Moonshot AI', 'Z.ai (Zhipu AI)': 'Z.ai'}
eci = list(csv.DictReader(open(sys.argv[1])))
for r in eci:
    r['lab'] = ORG.get(r['Organization'], r['Organization']); r['d'] = D(r['date']); r['eci'] = float(r['eci'])
eci.sort(key=lambda r: (r['d'], -r['eci']))
lead = []; best = None
for r in eci:
    if best is None or r['eci'] > best['eci']:
        lead.append(dict(start=r['d'], lab=r['lab'], model=r['Model'], eci=r['eci'],
                         lo=float(r['eci_ci_low'] or 'nan'), hi=float(r['eci_ci_high'] or 'nan'),
                         prev_eci=best['eci'] if best else None, prev_hi=None))
        best = r
for i, l in enumerate(lead):
    l['end'] = lead[i + 1]['start'] if i + 1 < len(lead) else None
    l['days_held'] = ((l['end'] or END) - l['start']).days
    l['margin'] = None if l['prev_eci'] is None else round(l['eci'] - l['prev_eci'], 2)
    l['beats_prev_ci'] = None if l['prev_eci'] is None else int(l['lo'] > l['prev_eci'])
with open('leadership_timeline.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['start_date', 'end_date', 'lab', 'model', 'eci', 'eci_ci_low', 'eci_ci_high', 'margin_over_previous_leader',
                'ci_low_above_previous_point', 'days_held', 'source_url', 'note'])
    for l in lead:
        w.writerow([l['start'], l['end'] or '', l['lab'], l['model'], l['eci'], l['lo'], l['hi'], l['margin'] if l['margin'] is not None else '',
                    '' if l['beats_prev_ci'] is None else l['beats_prev_ci'], l['days_held'],
                    'https://epoch.ai/data/benchmark_data.zip (epoch_capabilities_index/eci_scores.csv)',
                    'Epoch ECI current vintage (fetched 2026-12-21 13:20 UTC), applied retroactively by model release date; leader = new running maximum'])
lead_days = Counter()
for l in lead:
    a = max(l['start'], date(2023, 1, 1)); b = l['end'] or END
    if b > a: lead_days[l['lab']] += (b - a).days

# ---------- helpers ----------
L = (END - START).days

def count_in(dates, t, W):
    return sum(1 for d in dates if t < d <= t + timedelta(W))

def rr_stat(events, outcomes, W, rate):
    obs = exp = 0.0
    for t in events:
        expo = min(W, (END - t).days)
        if expo <= 0: continue
        obs += sum(1 for d in outcomes if t < d <= t + timedelta(expo)); exp += rate * expo
    return obs, exp

def event_study(events, outcomes, label, Ws=(7, 30, 60), nperm=10000, nboot=5000):
    events = sorted({e for e in events if START <= e <= END})
    outcomes = [o for o in outcomes if START <= o <= END]
    rate = len(outcomes) / L
    res = {'label': label, 'n_events': len(events), 'n_outcomes': len(outcomes), 'base_rate_per_30d': round(rate * 30, 3), 'windows': {}}
    offs = [random.randrange(L) for _ in range(nperm)]
    for W in Ws:
        obs, exp = rr_stat(events, outcomes, W, rate)
        rr = obs / exp if exp else float('nan')
        lrr = abs(math.log(rr)) if rr > 0 else float('inf')
        ge = 0
        for off in offs:
            sh = [START + timedelta((e - START).days + off) if (e - START).days + off < L else START + timedelta((e - START).days + off - L) for e in events]
            o2, e2 = rr_stat(sh, outcomes, W, rate)
            r2 = o2 / e2 if e2 else 1
            if (abs(math.log(r2)) if r2 > 0 else float('inf')) >= lrr - 1e-12: ge += 1
        boots = []
        for _ in range(nboot):
            s = [random.choice(events) for _ in events]
            o2, e2 = rr_stat(s, outcomes, W, rate)
            boots.append(o2 / e2 if e2 else float('nan'))
        boots.sort()
        res['windows'][W] = dict(observed=int(obs), expected=round(exp, 2), rr=round(rr, 2),
                                 ci95=[round(boots[int(.025 * nboot)], 2), round(boots[int(.975 * nboot) - 1], 2)],
                                 p_perm=round(ge / nperm, 3))
    return res

# ---------- (b) event study ----------
comp_lead_dates = [l['start'] for l in lead if l['lab'] != 'Anthropic']
anth_lead_dates = [l['start'] for l in lead if l['lab'] == 'Anthropic']
E2 = sorted({D(r['date']) for r in merged if r['took_sota'] == '1'})
comp_major = sorted({D(r['date']) for r in merged if r['is_major'] == '1'})
studies = [
    event_study(comp_lead_dates, A_all, 'E1 competitor takes Epoch ECI #1 -> Anthropic release (all dates)'),
    event_study(E2, A_all, 'E2 competitor took_sota=1 -> Anthropic release (all dates)'),
    event_study(comp_lead_dates, A_ga, 'E1ga -> Anthropic GA release dates (secondary)'),
    event_study(A_all, comp_major, 'R1 Anthropic release -> competitor flagship (is_major=1)'),
    event_study(anth_lead_dates, comp_major, 'R2 Anthropic takes ECI #1 -> competitor flagship'),
]
# lead/follow sign test
def nearest_gaps(xs, ys):
    return [min((x - y).days for y in ys if True) if False else min(((x - y).days for y in ys), key=abs) for x in xs]
cm = [d for d in comp_major if START <= d <= END]
gaps = nearest_gaps(cm, A_all)
before = sum(1 for g in gaps if 1 <= g <= 7)   # competitor 1-7 days AFTER an Anthropic release
after = sum(1 for g in gaps if -7 <= g <= -1)  # competitor 1-7 days BEFORE an Anthropic release
same = sum(1 for g in gaps if g == 0)
def binom_two_sided(k, n):
    if n == 0: return 1.0
    pk = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in pk if p <= pk[k] + 1e-15))
perm_same = []
for _ in range(5000):
    off = random.randrange(L)
    sh = [START + timedelta(((d - START).days + off) % L) for d in cm]
    perm_same.append(sum(1 for d in sh if d in set(A_all)))
leadfollow = dict(n_competitor_flagships=len(cm), competitor_within_1_7d_after_anthropic=before,
                  competitor_within_1_7d_before_anthropic=after, sign_test_p=round(binom_two_sided(min(before, after), before + after), 3),
                  same_day=same, same_day_perm_mean=round(sum(perm_same) / len(perm_same), 2),
                  same_day_perm_p_ge=round(sum(1 for x in perm_same if x >= same) / len(perm_same), 3),
                  same_day_pairs=[str(d) for d in cm if d in set(A_all)])

# ---------- (a) inter-release gaps ----------
labs = ['OpenAI', 'Google DeepMind', 'xAI', 'Meta', 'DeepSeek', 'Alibaba', 'Moonshot AI', 'Mistral AI', 'Z.ai']
gap_tab = {}
for lab in labs + ['Anthropic']:
    ds = A_all if lab == 'Anthropic' else sorted({D(r['date']) for r in merged if r['lab'] == lab and r['is_major'] == '1'})
    gy = defaultdict(list)
    for a, b in zip(ds, ds[1:]): gy[b.year].append((b - a).days)
    gap_tab[lab] = {y: dict(n=len(v), median=sorted(v)[len(v) // 2], min=min(v), max=max(v)) for y, v in sorted(gy.items())}
    gap_tab[lab]['n_releases'] = len(ds)
pool = defaultdict(list)
for lab in labs:
    ds = sorted({D(r['date']) for r in merged if r['lab'] == lab and r['is_major'] == '1'})
    for a, b in zip(ds, ds[1:]): pool[b.year].append((b - a).days)
def med(v): v = sorted(v); n = len(v); return (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2) if v else None
pooled = {y: dict(n=len(v), median=med(v), p25=sorted(v)[len(v) // 4], p75=sorted(v)[3 * len(v) // 4]) for y, v in sorted(pool.items())}
industry_counts = Counter(D(r['date']).year for r in merged if r['is_major'] == '1')
frontier_dates_by_year = Counter(d.year for d in sorted({D(r['date']) for r in merged if r['is_major'] == '1'}))
# ECI frontier gain per year (running max at year end)
def runmax(upto):
    v = [r['eci'] for r in eci if r['d'] <= upto]; return max(v) if v else None
eci_yearend = {y: runmax(date(y, 12, 31) if y < 2026 else END) for y in (2023, 2024, 2025, 2026)}
leader_changes_by_year = Counter(l['start'].year for l in lead)

# ---------- (c) holiday window & conferences ----------
frontier = [r for r in merged if r['is_major'] == '1' or r['tier'] == 'flagship']
fr_dates = [(D(r['date']), r['lab'], r['model']) for r in frontier]
hol = {}
for y in (2022, 2023, 2024, 2025, 2026):
    a, b = date(y, 12, 18), date(y + 1, 1, 5)
    inwin = [(str(d), lab, m) for d, lab, m in fr_dates if a <= d <= b]
    anth_in = [str(d) for d in A_all if a <= d <= b]
    yr_total = sum(1 for d, _, _ in fr_dates if a - timedelta(183) <= d <= a + timedelta(182))
    hol[f'{y}/{y+1}'] = dict(frontier_releases=len(inwin), uniform_expectation=round(yr_total * 19 / 365, 1), list=inwin, anthropic=anth_in,
                             note='partial: window ends 2026-12-21 (today)' if y == 2026 else '')
# conference weeks (dates from memory for 2023-2025, NOT re-verified; 2026 from competitor_releases notes)
conf = {'Google I/O': ['2023-05-10', '2024-05-14', '2025-05-20', '2026-05-19'],
        'OpenAI DevDay': ['2023-11-06', '2024-10-01', '2025-10-06', '2026-09-29'],
        'NeurIPS (opening day)': ['2023-12-10', '2024-12-10', '2025-12-02']}
all_fr = sorted({d for d, _, _ in fr_dates})
rate_fr = sum(1 for d in all_fr if START <= d <= END) / L
conf_res = {}
for k, ds in conf.items():
    n = 0; expo = 0
    for s in ds:
        c = D(s); n += sum(1 for d in all_fr if c - timedelta(3) <= d <= c + timedelta(3)); expo += 7
    conf_res[k] = dict(frontier_release_days_within_pm3d=n, expected_uniform=round(rate_fr * expo, 2))
wd = Counter(d.weekday() for d in all_fr if d.year >= 2025)
wdA = Counter(d.weekday() for d in A_all)

# ---------- (d) 2027 reference class ----------
def pois_q(lam, q):
    c = 0; k = 0; p = math.exp(-lam)
    while True:
        c += p
        if c >= q: return k
        k += 1; p *= lam / k
ref = {}
for lab in labs + ['Anthropic (all release dates)', 'Anthropic (opus/fable/mythos/legacy dates)']:
    if lab.startswith('Anthropic (all'): ds = A_all
    elif lab.startswith('Anthropic'): ds = sorted({D(r['date']) for r in anth if r['family'] in ('opus', 'fable', 'mythos', 'legacy')})
    else: ds = sorted({D(r['date']) for r in merged if r['lab'] == lab and r['is_major'] == '1'})
    if not ds: continue
    first = max(min(ds), date(2023, 1, 1))
    full_span = (END - first).days; n_full = sum(1 for d in ds if d >= first)
    recent = [d for d in ds if d >= date(2025, 1, 1)]
    lam_r = len(recent) / ((END - date(2025, 1, 1)).days) * 365
    lam_f = n_full / full_span * 365 if full_span > 0 else 0
    ref[lab] = dict(first=str(first), n_full=n_full, n_2025_26=len(recent),
                    rate_2025_26=round(lam_r, 2), pi80_2025_26=[pois_q(lam_r, .1), pois_q(lam_r, .9)],
                    rate_full=round(lam_f, 2), pi80_full=[pois_q(lam_f, .1), pois_q(lam_f, .9)],
                    n_2026=sum(1 for d in ds if d.year == 2026))

out = dict(n_corrections=n_corr, n_additions=n_add, n_merged=len(merged), leaders=len(lead), lead_days=dict(lead_days),
           leader_changes_by_year=dict(leader_changes_by_year), eci_yearend=eci_yearend,
           event_studies=studies, leadfollow=leadfollow, gaps=gap_tab, pooled_gaps=pooled,
           major_releases_by_year=dict(industry_counts), major_release_days_by_year=dict(frontier_dates_by_year),
           holiday=hol, conferences=conf_res, weekday_frontier_2025_26=dict(wd), weekday_anthropic=dict(wdA), ref2027=ref)
json.dump(out, open('results.json', 'w'), indent=1, default=str)

# ---------- plots ----------
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    SER = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
    TXT = '#1f1f1f'; GRID = '#e6e6e6'
    plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#bdbdbd', 'axes.labelcolor': TXT, 'xtick.color': TXT, 'ytick.color': TXT})
    # 1 leadership step chart
    fig, ax = plt.subplots(figsize=(10, 4.2))
    labcol = {'OpenAI': SER[0], 'Anthropic': SER[1], 'Google DeepMind': SER[2], 'Meta': SER[3]}
    for l in lead:
        b = l['end'] or END
        ax.plot([l['start'], b], [l['eci'], l['eci']], color=labcol.get(l['lab'], '#888'), lw=2.5, solid_capstyle='round')
    for lab, c in labcol.items():
        ax.plot([], [], color=c, lw=2.5, label=lab)
    ax.legend(frameon=False, loc='upper left'); ax.grid(axis='y', color=GRID); ax.set_ylabel('Frontier ECI (running max)')
    ax.set_title('Who held the top Epoch Capabilities Index score, by release date', loc='left', color=TXT)
    ax.spines[['top', 'right']].set_visible(False)
    for d in A_all: ax.axvline(d, color='#f47230', alpha=.18, lw=1)
    ax.text(0.99, 0.02, 'faint orange lines = Anthropic release dates', transform=ax.transAxes, ha='right', fontsize=8, color='#666')
    fig.tight_layout(); fig.savefig('leadership_timeline.png', dpi=150); plt.close(fig)
    # 2 gap strip chart per year (pooled competitors vs Anthropic)
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, y in enumerate((2023, 2024, 2025, 2026)):
        v = pool.get(y, [])
        ax.scatter([i - .12 + random.uniform(-.06, .06) for _ in v], v, s=18, color=SER[0], alpha=.7, label='Competitor labs (is_major=1)' if i == 0 else None)
        ga = [(b - a).days for a, b in zip(A_all, A_all[1:]) if b.year == y]
        ax.scatter([i + .12 + random.uniform(-.06, .06) for _ in ga], ga, s=18, color=SER[1], alpha=.8, label='Anthropic (any release)' if i == 0 else None)
        if v: ax.plot([i - .25, i], [med(v)] * 2, color=TXT, lw=2)
        if ga: ax.plot([i, i + .25], [med(ga)] * 2, color=TXT, lw=2)
    ax.set_xticks(range(4)); ax.set_xticklabels(['2023', '2024', '2025', '2026']); ax.set_yscale('log'); ax.set_yticks([7, 14, 30, 60, 120, 240, 480]); ax.set_yticklabels(['7', '14', '30', '60', '120', '240', '480']); ax.minorticks_off(); ax.set_ylabel('Days since the lab\'s previous release (log)')
    ax.set_title('Inter-release gaps shrank every year (black bars = medians)', loc='left', color=TXT)
    ax.grid(axis='y', color=GRID); ax.spines[['top', 'right']].set_visible(False); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig('gaps_by_year.png', dpi=150); plt.close(fig)
    # 3 event study RR with CI
    fig, ax = plt.subplots(figsize=(8, 4.2)); yt = []; k = 0
    for s in studies:
        for W in (7, 30, 60):
            r = s['windows'][W]; yt.append(f"{s['label'].split(' ')[0]} {W}d (n={s['n_events']})")
            ax.plot([max(r['ci95'][0], .2), r['ci95'][1]], [k, k], color=SER[0], lw=2); ax.scatter([max(r['rr'], .05)], [k], color=SER[0], s=30, zorder=3); k += 1
    ax.axvline(1, color='#999', lw=1); ax.set_xscale('log'); ax.set_xlim(.2, 3); ax.set_xticks([.25, .5, 1, 2]); ax.set_xticklabels(['0.25', '0.5', '1', '2']); ax.minorticks_off(); ax.set_yticks(range(k)); ax.set_yticklabels(yt, fontsize=8); ax.invert_yaxis()
    ax.set_xlabel('Rate ratio vs baseline (95% bootstrap interval; lower ends at 0 drawn to 0.2)'); ax.set_title('Event study: rate ratio of the outcome after each event type', loc='left', color=TXT)
    ax.spines[['top', 'right']].set_visible(False); fig.tight_layout(); fig.savefig('event_study.png', dpi=150); plt.close(fig)
except ImportError:
    pass
print(json.dumps({k: out[k] for k in ('n_corrections', 'n_additions', 'n_merged', 'leaders')}))
