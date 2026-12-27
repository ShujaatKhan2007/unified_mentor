"""Data cleaning, feature engineering and route aggregation."""
from pathlib import Path
import pandas as pd

F = {"Lot's O' Nuts": (32.881893, -111.768036), "Wicked Choccy's": (32.076176, -81.088371),
     "Sugar Shack": (48.11914, -96.18115), "Secret Factory": (41.446333, -90.565487),
     "The Other Factory": (35.1175, -89.971107)}
_P = {"Lot's O' Nuts": ["Wonka Bar - Nutty Crunch Surprise", "Wonka Bar - Fudge Mallows", "Wonka Bar -Scrumdiddlyumptious"],
      "Wicked Choccy's": ["Wonka Bar - Milk Chocolate", "Wonka Bar - Triple Dazzle Caramel"],
      "Sugar Shack": ["Laffy Taffy", "SweeTARTS", "Nerds", "Fun Dip", "Fizzy Lifting Drinks"],
      "Secret Factory": ["Everlasting Gobstopper", "Lickable Wallpaper", "Wonka Gum"],
      "The Other Factory": ["Hair Toffee", "Kazookles"]}
FACTORY = {p: f for f, ps in _P.items() for p in ps}
ABBR = dict(x.split(":") for x in (
 "Alabama:AL,Alaska:AK,Arizona:AZ,Arkansas:AR,California:CA,Colorado:CO,Connecticut:CT,Delaware:DE,District of Columbia:DC,"
 "Florida:FL,Georgia:GA,Hawaii:HI,Idaho:ID,Illinois:IL,Indiana:IN,Iowa:IA,Kansas:KS,Kentucky:KY,Louisiana:LA,Maine:ME,"
 "Maryland:MD,Massachusetts:MA,Michigan:MI,Minnesota:MN,Mississippi:MS,Missouri:MO,Montana:MT,Nebraska:NE,Nevada:NV,"
 "New Hampshire:NH,New Jersey:NJ,New Mexico:NM,New York:NY,North Carolina:NC,North Dakota:ND,Ohio:OH,Oklahoma:OK,Oregon:OR,"
 "Pennsylvania:PA,Rhode Island:RI,South Carolina:SC,South Dakota:SD,Tennessee:TN,Texas:TX,Utah:UT,Vermont:VT,Virginia:VA,"
 "Washington:WA,West Virginia:WV,Wisconsin:WI,Wyoming:WY").split(","))

def load(path=Path(__file__).parent / "data" / "Nassau_Candy_Distributor.csv"):
    d = pd.read_csv(path)
    for c in ["Order Date", "Ship Date"]:
        d[c] = pd.to_datetime(d[c], format="%d-%m-%Y", errors="coerce")
    for c in ["City", "State/Province", "Region", "Country/Region", "Ship Mode"]:
        d[c] = d[c].str.strip()
    d = d.dropna(subset=["Order Date", "Ship Date"])
    d["Raw Lead Time"] = (d["Ship Date"] - d["Order Date"]).dt.days
    d = d[d["Raw Lead Time"] >= 0].copy()
    # Source ship dates carry a year offset (raw gaps 904-1642 days). Recover transit days (assumption).
    d["Lead Time"] = (d["Raw Lead Time"] - 904) % 365
    d["Factory"] = d["Product Name"].map(FACTORY)
    d["State Route"] = d["Factory"] + " → " + d["State/Province"]
    d["Region Route"] = d["Factory"] + " → " + d["Region"]
    return d

def routes(d, by="State Route", threshold=5, min_n=20):
    mode_avg = d.groupby("Ship Mode")["Lead Time"].mean()
    d = d.assign(exp=d["Ship Mode"].map(mode_avg), late=d["Lead Time"] > threshold)
    r = d.groupby(by).agg(Shipments=("Order ID", "size"), Orders=("Order ID", "nunique"),
        Avg=("Lead Time", "mean"), Std=("Lead Time", "std"), Delay=("late", "mean"), exp=("exp", "mean"))
    r = r[r.Shipments >= min_n].copy()
    lo, hi = r.Avg.min(), r.Avg.max()
    r["Score"] = 100.0 if hi == lo else 100 * (hi - r.Avg) / (hi - lo)
    r["vs Mode Mix"] = r.Avg - r.pop("exp")
    r["Delay"] *= 100
    return r.rename(columns={"Avg": "Avg Days", "Std": "Std Dev", "Delay": "Delayed %"}).sort_values(["Avg Days", "Shipments"], ascending=[True, False]).round(2)
