import json
import math
import sys
from pathlib import Path


def check(d):
    for key in ("width", "length", "rf", "pcb_w", "pcb_h", "pack_w", "pack_h",
                "rail_v", "rail_ma", "min_v", "efficiency", "margin", "charge_ma"):
        x = d[key]
        if type(x) not in (int, float) or not math.isfinite(x) or x <= 0:
            raise ValueError(key)
    if d["efficiency"] > 1 or d["margin"] < 1 or d["rf"] >= d["length"]:
        raise ValueError("efficiency/margin/rf")
    demand = math.ceil(d["rail_v"] * d["rail_ma"] * d["margin"] /
                       (d["min_v"] * d["efficiency"]))
    issues = []
    if d["pcb_w"] > d["width"] or d["pcb_h"] + d["rf"] > d["length"]:
        issues.append("BOARD_OVERFLOW")
    if not any(w <= d["pcb_w"] and h <= d["pcb_h"] for w, h in
               [(d["pack_w"], d["pack_h"]), (d["pack_h"], d["pack_w"])]):
        issues.append("PACK_OVERFLOW")
    for key, target in [("continuous_ma", demand), ("max_charge_ma", d["charge_ma"])]:
        x = d[key]
        if x is None:
            issues.append("UNKNOWN_" + key.upper())
        elif type(x) not in (int, float) or not math.isfinite(x) or x < 0:
            raise ValueError(key)
        elif x < target:
            issues.append("LOW_" + key.upper())
    for key in ["protected", "isolation_verified", "dimensions_verified"]:
        if d[key] is not True:
            issues.append("VERIFY_" + key.upper())
    return {"battery_budget_ma": demand, "issues": issues}


if __name__ == "__main__":
    try:
        result = check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")))
    except (KeyError, IndexError, ValueError, TypeError, OSError) as e:
        print("INVALID", e)
        sys.exit(2)
    print(json.dumps(result))
    sys.exit(int(bool(result["issues"])))
