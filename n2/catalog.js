const resolved={}, lib={};
for (const [number,mpn] of Object.entries(parts)) {
 let rows;
 for(let i=0;i<16;i++){
  try{rows=await eda.lib_Device.search(number,undefined,undefined,undefined,14,1);if(rows?.length)break}
  catch(e){if(i===15) throw e}
  await new Promise(r=>setTimeout(r,500));
 }
 if (!rows?.length) throw Error("No catalog results for "+number);
 const matches=rows.filter(x=>x.supplierId===number && x.name===mpn && x.model3DUuid);
 if (matches.length!==1) throw Error("Check supplier number and model: "+number);
 resolved[number]=matches[0];
}
for (const [ref,number] of Object.entries(supply)) lib[ref]=resolved[number];
let b;
for(let i=0;i<50 && !b?.pcb;i++){b=(await eda.dmt_Board.getAllBoardsInfo())?.[0];if(!b?.pcb)await new Promise(r=>setTimeout(r,200))}
const result={};
for(let isSch of [true,false]){
 const id=isSch?b.schematic.page[0].uuid:b.pcb.uuid;
 await eda.dmt_EditorControl.openDocument(id);
 if(!await eda.dmt_EditorControl.waitForDocumentReady(id,20000))throw Error('doc');
 const group=isSch?eda.sch_PrimitiveComponent:eda.pcb_PrimitiveComponent;
 let i=0;
 for(const [des,dev] of Object.entries(lib)){
   let obj={uuid:dev.uuid,libraryUuid:dev.libraryUuid};
   try{
    const a=isSch?await group.create(obj,200+300*(i%5),1000-220*Math.floor(i/5)):await group.create(obj,des==='J1'||des==='J2'?2:1,200+1000*(i%5),1000+1200*Math.floor(i/5),0,false);
    if(!a)throw Error('no component');
    await a.setState_Designator(des).setState_UniqueId('BFC'+(81000+i)).done();
    result[(isSch?'sch':'pcb')+des]=a.getState_Designator();
   }catch(e){result[(isSch?'sch':'pcb')+des]=String(e)}
   i++;
 }
 result[isSch?'savesch':'savepcb']=isSch?await eda.sch_Document.save():await eda.pcb_Document.save();
 await eda.sch_SourceDocument.waitForPersistReady({projectId:b.parentProjectUuid,timeoutMs:30000});
}
return result;
