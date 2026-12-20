let b;
for(let i=0;i<40 && !b?.pcb;i++) {
  b=(await eda.dmt_Board.getAllBoardsInfo())?.[0];
  if(!b?.pcb) await new Promise(r=>setTimeout(r,250));
}
if (!b?.pcb) throw Error("missing pcb");
async function open(id) {
  await eda.dmt_EditorControl.openDocument(id);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(id,15000)) throw Error("timeout");
}
await open(b.schematic.page[0].uuid);
const notes=await eda.sch_PrimitiveText.getAll();
await open(b.pcb.uuid);
const shapes=await eda.pcb_PrimitivePolyline.getAll();
return {notes:notes.length, shapes:shapes.map(p=>[p.layer,p.polygon.polygon])};


