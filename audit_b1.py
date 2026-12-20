"""Fail if the saved editor result differs from the pin map. Keep personal metadata out."""
from carrier import *
from copper import verify

def review(folder):
    data=json.loads((folder/"report.json").read_text(encoding="utf8"))
    def mapping(table):
        return {(c["props"]["Designator"],str(i)):pin["net"] for c in table["components"].values()
                for i,pin in c["pinInfoMap"].items()}
    a,b=mapping(data["sn"]),mapping(data["pn"])
    expected={(r,str(i)):n if n!="-" else "" for r,(_,_,_,pins) in parts.items()
              for i,(_,n,_) in enumerate(pins,1)}
    if a!=b or a!=expected or data["pads"]!=len(a) or data["sch"]!=len(parts) or data["comp"]!=len(parts):
        raise ValueError("Unexpected editor netlist or pad count")
    if verify() or data["erc"] or data["drc"]["state"]!="passed" or data["rats"]["items"]:
        raise ValueError("Check editor report and clearances")
    return dict(refs=data["sch"],pins=len(a),routes=len(tracks),vias=len(vias),erc=len(data["erc"]),
                drc=data["drc"]["totalCount"],rats=len(data["rats"]["items"]),matching_pin_maps=True)

if __name__=="__main__":
    print(json.dumps(review(Path(sys.argv[1])),indent=2))
