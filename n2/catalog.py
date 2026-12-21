"""Resolve real components with JLCEDA Pro. Never ship the catalog cache."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from layout import make
from verify import cli
from .design import STAGE, SUPPLY, Library, build

PARTS = {
    "C124381":"B-2100S08P-A110", "C124375":"B-2100S02P-A110", "C5208201":"BQ25170DSGR",
    "C2649430":"MAX40200AUK+T", "C23070":"0603WAF5761T5E", "C22967":"0603WAF2702T5E",
    "C25804":"0603WAF1002T5E", "C19666":"CL10A475KO8NNNC", "C15849":"CL10A105KB8NNNC",
    "C23630":"CL10A225KO8NNNC", "C963199":"SK-22D11-G040", "C13564":"NCP18XH103F03RB",
}
def populate(root=STAGE):
    env=cli("doctor")
    if not env["connected"] or not env["versionMatch"]:
        raise RuntimeError("Check desktop and CLI versions")
    root.parent.mkdir(parents=True,exist_ok=True)
    make(root,json.loads((Path(__file__).parents[1]/"c2/config.json").read_text()))
    for pattern,count in [("pcb/*.epcb2",3),("sch/*/*.esch2",2)]:
        p,=root.glob(pattern)
        lines=p.read_text(encoding="utf8").splitlines()
        p.write_text("\n".join(lines[:count])+"\n",encoding="utf8")
    project,=root.glob("*.eprj3")
    sid=cli("open","--headless","--path",project.resolve().as_posix())["sessionId"]
    try:
        config="const supply="+json.dumps(SUPPLY)+", parts="+json.dumps(PARTS)+";\n"
        with TemporaryDirectory() as temp:
            path=Path(temp)/"populate.js"
            path.write_text(config+Path(__file__).with_suffix(".js").read_text(encoding="utf8"),encoding="utf8")
            result=cli("invoke","--session",sid,"--code-file",path.as_posix(),"--timeout","180000")
        for side in ("sch","pcb"):
            if not result["save"+side] or any(result[side+r]!=r for r in SUPPLY):
                raise ValueError(result)
    finally:
        cli("session","close","--session",sid)
    model=build(Library(root))
    if (issues:=model.audit()[0]):raise ValueError(issues)
    print(len(model.parts),"components,",len(model.pins),"pins")
if __name__=="__main__":
    populate()
