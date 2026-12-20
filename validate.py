from verify import cli
import json,sys,time
from pathlib import Path
def run(folder,fill):
    env=cli("doctor")
    if not (env["connected"] and env["versionMatch"]):
        raise RuntimeError("doctor")
    sid=cli("open","--headless","--path",next(folder.glob("*.eprj3")).resolve().as_posix())["sessionId"]
    try:
        js=Path("read.js").read_text().split("const shapes")[0].replace("const notes=await eda.sch_PrimitiveText.getAll();","const sch=await eda.sch_PrimitiveComponent.getAll();const erc=await eda.sch_Drc.check(true,false,true);const sn=JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));")
        js+="""
const comp=await eda.pcb_PrimitiveComponent.getAll();
const pads=await eda.pcb_PrimitivePad.getAll();
if(FILL){
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  if(!await eda.pcb_Document.save()) throw Error('save');
  await eda.sch_SourceDocument.waitForPersistReady({projectId:b.parentProjectUuid,timeoutMs:20000});
}
const drc=await eda.pcb_Drc.checkDetailed({includeGroups:true});
const rats=await eda.pcb_Document.getRatlines({limit:1000});
if(!FILL){
  await eda.pcb_Document.zoomToBoardOutline();
  const f=await eda.dmt_EditorControl.getCurrentRenderedAreaImage(await eda.dmt_EditorControl.openDocument(b.pcb.uuid));
  if(f) await eda.sys_FileSystem.saveFileToFileSystem(IMAGE,f);
}
const pn=JSON.parse(await eda.pcb_Net.getNetlist("JLCEDA"));return {pn,sn,erc,sch:sch.length,comp:comp.length,pads:pads.length,drc,rats};
""".replace("FILL",json.dumps(fill)).replace("IMAGE",json.dumps((folder/"pcb.png").resolve().as_posix()))
        target=folder/"inspect.js"
        target.write_text(js,encoding="utf8")
        r=cli("invoke","--session",sid,"--code-file",target.resolve().as_posix(),"--timeout","90000")
        target.unlink()
        (folder/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding="utf8")
        print(r["sch"],r["comp"],r["pads"],r["drc"]["state"],r["drc"]["totalCount"],len(r["rats"]["items"]))
        print(str(r["drc"].get("groups"))[:400],str(r["drc"].get("violations"))[:400])
    finally:
        cli("session","close","--session",sid)
if __name__=="__main__":
    run(Path(sys.argv[1]),"--fill" in sys.argv)


