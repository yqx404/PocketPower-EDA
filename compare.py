"""Compare user-entered battery listings without assuming a discharge rate from capacity."""
import json
import math
import sys
from pathlib import Path
from budget import check, clearance


def compare(board, offers):
    rows = []
    for pack in offers:
        for k in ("thickness", "mah", "yuan"):
            n = pack[k]
            if k == "yuan" and n is None:
                continue
            if type(n) not in (int, float) or not math.isfinite(n) or n <= 0:
                raise ValueError(k)
        if not isinstance(pack["name"], str) or not pack["name"].strip():
            raise ValueError("name")
        d = dict(board)
        for k in ("pack_w", "pack_h", "continuous_ma", "max_charge_ma", "protected"):
            d[k] = pack.get(k)
        d["thickness"] = pack["thickness"]
        cw,ch=clearance(d)
        r = check(d)
        if d["protected"] is False:
            r["issues"].append("NO_PROTECTION")
        if d["continuous_ma"] is not None:
            r["shortfall_ma"] = max(0, r["battery_budget_ma"] - d["continuous_ma"])
        w, h = d["pack_w"], d["pack_h"]
        r["overflow_mm"] = min(([max(0, round(x-cw,4)), max(0, round(y-ch,4))]
                                for x, y in ((w,h),(h,w))), key=sum)
        hard = any(e.startswith("LOW_") or e.endswith("_OVERFLOW") or e == "NO_PROTECTION"
                   for e in r["issues"])
        status = "exclude" if hard else "review" if r["issues"] else "fit"
        rows.append(dict(name=pack["name"], status=status, mah=pack["mah"],
                         mm3=round(w*h*pack["thickness"], 2), yuan=pack["yuan"], **r))
    return sorted(rows, key=lambda r: (("fit", "review", "exclude").index(r["status"]),
                                       r["yuan"] or math.inf, r["mm3"]))


if __name__ == "__main__":
    def read(p):
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    try:
        print(json.dumps(compare(read(sys.argv[1]), read(sys.argv[2])),
                         ensure_ascii=False, indent=2))
    except (KeyError, ValueError, TypeError, IndexError, OSError) as exc:
        sys.exit("INVALID " + str(exc))
