"""Make the README figures from data/processed/ed_quarterly_tidy.csv."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BLUE, RED, GREY, INK = "#0b4f8a", "#c1121f", "#9aa2b1", "#10131a"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9aa2b1", "axes.titleweight": "bold", "axes.titlesize": 13})

d = pd.read_csv("data/processed/ed_quarterly_tidy.csv", parse_dates=["quarter"])
state = d[(d.code == 99999)]
allq = state[state.triage == "ALL"].set_index("quarter")
mix = state.pivot_table(index="quarter", columns="triage", values="attendances")
hosp = d[(d.code != 99999) & (d.triage == "ALL") & (d.facility != "Caloundra Hospital")]
last_q = hosp.quarter.max()
top26 = pd.read_csv("transform/seeds/major_ed_hospitals.csv").code  # Qld Health's 26 largest EDs
maj = hosp[hosp.code.isin(top26)]
maj26 = maj.assign(w=maj.attendances * maj.stay_within_4h_pct).groupby("quarter").apply(lambda g: g.w.sum() / g.attendances.sum())
LAST = last_q.strftime("%b %Y")
FIRST = hosp.quarter.min().strftime("%b %Y")
events = {"2021-09-01": "1", "2022-06-01": "2", "2023-09-01": "3", "2025-09-01": "4"}

# Figure 1: 4-hour rate
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.plot(allq.index, allq.stay_within_4h_pct, color=BLUE, lw=2.4, marker="o", ms=3, label="All public EDs")
ax.plot(maj26.index, maj26.values, color=RED, lw=2.4, marker="o", ms=3, label="26 major EDs")
for q, k in events.items():
    ax.axvline(pd.Timestamp(q), color=INK, ls=":", lw=1, alpha=.5)
    ax.text(pd.Timestamp(q), 81, k, ha="center", va="center", color="white", fontsize=9, fontweight="bold",
            bbox=dict(boxstyle="circle,pad=0.3", fc=INK, ec="none"))
for s, c in [(allq.stay_within_4h_pct, BLUE), (maj26, RED)]:
    ax.annotate(f"{s.iloc[-1]:.1f}%", (s.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points", color=c, fontweight="bold", va="center")
ax.set_ylim(40, 84); ax.set_ylabel("% leaving ED within 4 hours")
ax.set_title(f"Share of patients leaving the ED within 4 hours, {FIRST} – {LAST}", loc="left")
ax.legend(frameon=False, loc="lower left"); ax.grid(axis="y", color="#dfe2e7")
fig.text(0.01, 0.01, "1 fever-clinic visits in ED data · 2 Omicron + flu · 3 diversion clinics open · 4 record flu season", fontsize=9, color="#5a6170")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig("figures/fig1_four_hour_rate.png", dpi=160)

# Figure 2: triage mix
fig, ax = plt.subplots(figsize=(10, 4.2))
urg = (mix["1"] + mix["2"] + mix["3"]) / 1000
low = (mix["4"] + mix["5"]) / 1000
ax.fill_between(urg.index, urg, color=BLUE, alpha=.15); ax.plot(urg.index, urg, color=BLUE, lw=2.4, label="Urgent (cat 1–3)")
ax.plot(low.index, low, color=GREY, lw=2.2, label="Less urgent (cat 4–5)")
ax.set_ylim(0, 420); ax.set_ylabel("Attendances per quarter (thousands)")
ax.set_title(f"Urgent demand {'rose' if urg.iloc[-1] >= urg.iloc[0] else 'fell'} "
             f"{abs(urg.iloc[-1] / urg.iloc[0] - 1):.0%}; low-urgency counts fell in steps", loc="left")
ax.legend(frameon=False, loc="lower left"); ax.grid(axis="y", color="#dfe2e7")
fig.tight_layout(); fig.savefig("figures/fig2_triage_mix.png", dpi=160)

# Figure 3: dumbbell, 26 major EDs
first_q = maj.quarter.min()
a = maj[maj.quarter == first_q].set_index("facility").stay_within_4h_pct
b = maj[maj.quarter == last_q].set_index("facility").stay_within_4h_pct
db = pd.DataFrame({"start": a, "end": b}).sort_values("end")
db.index = db.index.str.replace(" Hospital", "").str.replace(" Public", "")
fig, ax = plt.subplots(figsize=(8, 8.5))
for i, (n, r) in enumerate(db.iterrows()):
    ax.plot([r.start, r.end], [i, i], color=GREY, lw=1.6, zorder=1)
ax.scatter(db.start, range(len(db)), color=GREY, s=36, zorder=2, label=FIRST)
ax.scatter(db.end, range(len(db)), color=RED, s=40, zorder=3, label=LAST)
ax.set_yticks(range(len(db))); ax.set_yticklabels(db.index, fontsize=9.5)
ax.axvline(80, color="#dfe2e7", lw=1.2, zorder=0); ax.set_xlim(20, 90)
ax.set_xlabel("% leaving ED within 4 hours")
worse = int((db.end < db.start).sum())
ax.set_title("Every one of the 26 major EDs is below where it started" if worse == len(db)
             else f"{worse} of the {len(db)} major EDs are below where they started", loc="left")
ax.legend(frameon=False, loc="lower right"); fig.tight_layout(); fig.savefig("figures/fig3_major_eds.png", dpi=160)
print("figures written; major26 last =", round(maj26.iloc[-1], 1), "first =", round(maj26.iloc[0], 1))
