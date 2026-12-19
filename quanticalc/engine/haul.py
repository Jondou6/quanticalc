"""Truck haul: cycle time, trucks to keep the loader busy, hours and cost
per bank cubic yard - the Civil Estimate's haul math, shared by the Haul
calculator card. Moved unchanged from QuantiSheet's heavy.py (Dec 19)."""
import math
from decimal import Decimal

from .dmoney import D, cents

HUNDRED = Decimal(100)


def haul(h):
    """Truck haul: cycle time, trucks to keep the loader busy, hours and
    cost per bank cubic yard. Inputs (h): cy_bank, swell_pct, truck_cy
    (loose), miles, mph_loaded, mph_empty, load_min, dump_min, truck_hr,
    loader_cyhr (loose), loader_hr, trucks (blank = enough)."""
    bank = D(h.get("cy_bank"))
    loose = bank * (1 + D(h.get("swell_pct", 25)) / HUNDRED)
    miles = D(h.get("miles"))
    cyc = D(h.get("load_min", 4)) + D(h.get("dump_min", 2))
    for k in ("mph_loaded", "mph_empty"):
        v = D(h.get(k, 25))
        if v > 0:
            cyc += miles / v * 60
    cyc = cyc.quantize(Decimal("0.1"))
    truck_cy = D(h.get("truck_cy", 14))
    per_truck = (Decimal(60) / cyc * truck_cy) if cyc else Decimal(0)
    loader = D(h.get("loader_cyhr", 250))
    need = int(math.ceil(loader / per_truck)) if per_truck else 0
    trucks = int(D(h.get("trucks"))) or need      # 0 or blank = enough
    rate = min(loader, trucks * per_truck) if trucks else Decimal(0)
    hours = (loose / rate) if rate else Decimal(0)
    cost = hours * (trucks * D(h.get("truck_hr", 95)) +
                    D(h.get("loader_hr", 150)))
    return {"loose_cy": loose.quantize(Decimal("0.1")), "cycle_min": cyc,
            "truck_cyhr": per_truck.quantize(Decimal("0.1")),
            "trucks_needed": need, "trucks": trucks,
            "hours": hours.quantize(Decimal("0.1")), "cost": cents(cost),
            "per_bank_cy": cents(cost / bank) if bank else Decimal(0)}


