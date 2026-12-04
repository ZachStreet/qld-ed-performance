"""Build dashboard-ready CSVs from data/processed/ed_quarterly_tidy.csv."""
import pandas as pd
d = pd.read_csv('data/processed/ed_quarterly_tidy.csv', parse_dates=['quarter'])
d['q'] = d.quarter.dt.strftime('%Y-%m')
s = d[d.code == 99999]
a = s[s.triage == 'ALL'].set_index('q')
mix = s.pivot_table(index='q', columns='triage', values='attendances')
st = pd.DataFrame({
    'quarter': a.index,
    'label': pd.to_datetime(a.index).strftime("%b %Y"),
    'attendances': a.attendances.astype(int).values,
    'urgent_cat1_3': (mix['1'] + mix['2'] + mix['3']).astype(int).values,
    'less_urgent_cat4_5': (mix['4'] + mix['5']).astype(int).values,
    'seen_in_time_pct': a.seen_in_time_pct.values,
    'median_wait_min': a.median_wait_min.values,
    'stay_within_4h_pct': a.stay_within_4h_pct.values,
    'admit_within_4h_pct': a.admit_within_4h_pct.values,
    'left_after_tx_pct': a.left_after_tx_pct.values,
    'dnw_pct': a.dnw_pct.values,
})
st.to_csv('data/processed/statewide.csv', index=False)
h = d[(d.code != 99999) & (d.triage == 'ALL') & (d.facility != 'Caloundra Hospital')]
big = h[h.q == h.q.max()].nlargest(26, 'attendances').facility
hb = h[h.facility.isin(big)][['q', 'facility', 'attendances', 'seen_in_time_pct', 'median_wait_min',
                               'stay_within_4h_pct', 'admit_within_4h_pct', 'left_after_tx_pct']]
hb = hb.rename(columns={'q': 'quarter'})
hb.to_csv('data/processed/major_eds.csv', index=False)
print(st.to_string()); print(len(hb), sorted(big))
