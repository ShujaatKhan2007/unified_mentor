import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Table, Image, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from analysis import load, routes

S = getSampleStyleSheet(); d = load()
H = lambda t: P(t, S["Heading2"]); B = lambda t: P(t, S["BodyText"])
def T(df):
    df = df.reset_index()
    cell = lambda v: P(f"{v:.2f}" if isinstance(v, float) else str(v), S["BodyText"])
    w = [170] + [290 / (len(df.columns) - 1)] * (len(df.columns) - 1)
    return Table([[P(f"<b>{c}</b>", S["BodyText"]) for c in df.columns]] + [[cell(v) for v in r] for r in df.values.tolist()],
                 colWidths=w, style=[("GRID", (0, 0), (-1, -1), .4, colors.grey)], repeatRows=1)
def agg(by):
    return d.groupby(by).agg(Shipments=("Lead Time", "size"), Days=("Lead Time", "mean"),
                             Late=("Lead Time", lambda x: 100 * (x > 5).mean()))
def chart(by, f):
    plt.figure(figsize=(7, 3)); agg(by).Days.sort_values().plot.barh(); plt.xlabel("Average lead time (days)")
    plt.ylabel(""); plt.tight_layout(); plt.savefig(f, dpi=150); plt.close(); return Image(f, 450, 193)
def build(name, story):
    SimpleDocTemplate(f"reports/{name}.pdf", title=name.replace("_", " ")).build(story)

r = routes(d); cols = ["Shipments", "Avg Days", "Delayed %", "Score", "vs Mode Mix"]
recs = [
 "1. Fix date capture first. Validate that ship date is on or after order date and within a plausible window (for example 30 days), and reconcile historical records with carrier scans.",
 "2. Manage delay by ship mode. Standard Class drives nearly all shipments over 5 days; set a service target for it and monitor the share that misses.",
 "3. Review high-volume states that run slower than average (for example Tennessee, New Jersey, Indiana) before small routes.",
 "4. Do not move products between factories on lead time alone: factory and region averages differ by well under one day.",
 "5. Record freight cost, delivery date and carrier so that cost-time tradeoffs and true delivery performance can be measured."]
note = ("Raw ship-minus-order gaps range from 904 to 1642 days, which is not plausible for candy distribution. The gaps fall into "
        "three bands about 365 days apart, and (gap - 904) mod 365 yields 0-11 days ordered as expected by ship mode. All results use "
        "this inferred value. It is an assumption that the data owner has not confirmed; conclusions are conditional on it.")

build("Research_Paper", [
 P("Factory-to-Customer Shipping Route Efficiency at Nassau Candy Distributor", S["Title"]),
 H("Abstract"), B(f"We analyse {len(d):,} shipment lines from {d['Order ID'].nunique():,} orders (2024-2025). Mean adjusted lead time is "
   f"{d['Lead Time'].mean():.2f} days and {100*(d['Lead Time']>5).mean():.1f}% of lines exceed 5 days. Ship mode separates performance far more than geography or factory."),
 H("1. Data and cleaning"), B("18 fields; no missing values or duplicate rows were found. Dates were parsed as day-month-year and geographic text trimmed. No record had a negative gap. Each product was mapped to its factory."),
 B("<b>Data quality limitation.</b> " + note),
 H("2. Method"), B("A route is factory to customer state/province (also factory to region). Per route we compute shipment lines, mean and standard deviation of lead time, and delay frequency (over 5 days). "
   "Efficiency score = 100 x (slowest mean - route mean) / (slowest mean - fastest mean), among routes with at least 20 lines. 'vs Mode Mix' is the route mean minus the mean expected from its ship-mode mix; negative is better."),
 H("3. Exploratory analysis"), B("Volume by factory (Chocolate products dominate, so two factories carry most lines):"), T(agg("Factory")), Spacer(1, 8),
 B("By region:"), T(agg("Region")), chart("Region", "reports/region.png"),
 H("4. Ship mode"), T(agg("Ship Mode")), chart("Ship Mode", "reports/mode.png"),
 B("The ordering Same Day, First, Second, Standard is consistent. Note that the date correction was judged partly on this ordering, so it is not independent evidence. Freight charges are absent, so cost-time tradeoffs cannot be quantified; product cost per line is similar across modes."),
 H("5. Route benchmarking"), B(f"{len(r)} routes meet the 20-line minimum. Ten fastest:"), T(r[cols].head(10)), Spacer(1, 8),
 B("Ten slowest:"), T(r[cols].tail(10).iloc[::-1]),
 B("Many routes are small, and several lines can share one order, so rank positions are unstable. Treat differences of a few tenths of a day with caution."),
 H("6. Geographic bottlenecks"), B("States with at least 100 lines, slowest first:"),
 T(agg("State/Province").query("Shipments >= 100").sort_values("Days", ascending=False).head(8)),
 H("7. Recommendations")] + [B(x) for x in recs])

build("Executive_Summary", [
 P("Executive Summary: Nassau Candy Shipping Performance", S["Title"]),
 B("Prepared for government stakeholders."),
 H("Purpose"), B("To show where shipments from five factories to customers in the US and Canada are faster or slower, and what to improve."),
 H("Key findings"), B(f"- Typical adjusted lead time: {d['Lead Time'].mean():.1f} days across {len(d):,} shipment lines."),
 B(f"- {100*(d['Lead Time']>5).mean():.0f}% of lines take more than 5 days; this is concentrated in Standard Class."),
 B("- The four sales regions perform almost identically."), B("- Some states and routes are slower, but the gaps are modest."),
 H("Data reliability"), B(note), H("Recommended actions")] + [B(x) for x in recs])
