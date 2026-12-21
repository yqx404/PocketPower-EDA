let board;
for (let i = 0; i < 40 && !board?.pcb; ++i) {
  board = (await eda.dmt_Board.getAllBoardsInfo())?.[0];
  if (!board?.pcb) await new Promise(resolve => setTimeout(resolve, 250));
}
if (!board?.pcb || !board.schematic?.page[0]) throw Error("No board or page");
async function openDoc(id) {
  const tab = await eda.dmt_EditorControl.openDocument(id);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(id, 15000)) throw Error("Document not ready");
  return tab;
}
async function save(name, file) {
  if (!file || !await eda.sys_FileSystem.saveFileToFileSystem(dest + '/' + name, file)) {
    throw Error('File export failed for ' + name);
  }
}
await openDoc(board.schematic.page[0].uuid);
const erc = await eda.sch_Drc.check(true, false, true);
const sn = JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
if (exportFiles) {
  await save('schematic.pdf', await eda.sch_ManufactureData.getExportDocumentFile(
    'Schematic', 'PDF', {theme:'Default', lineWidth:'Always 1px', displayAttributesAsMenu:false,
                         exportWithinFrameOnly:false, size:'Original Size'},
    'Current Schematic', {range:'All', outputMethod:'Merged sheet'}));
}
const tab = await openDoc(board.pcb.uuid);
if (refill) {
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  if (!await eda.pcb_Document.save()) throw Error('Failed to save PCB');
  await eda.sch_SourceDocument.waitForPersistReady({projectId:board.parentProjectUuid, timeoutMs:20000});
}
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
const rats = await eda.pcb_Document.getRatlines({limit:1000});
const pn = JSON.parse(await eda.pcb_Net.getNetlist('JLCEDA'));
const pads = (await eda.pcb_PrimitivePad.getAll()).length;
if (exportFiles) {
  await save('Gerber.zip', await eda.pcb_ManufactureData.getGerberFile('Pocket-N2A', false, 'mm'));
  await save('PickAndPlace.xlsx',await eda.pcb_ManufactureData.getPickAndPlaceFile("Pocket-N2A","xlsx","mm"));
  await save('netlist.ipc', await eda.pcb_ManufactureData.getIpcD356AFile('Pocket-N2A'));
  await eda.pcb_Document.zoomToBoardOutline();
  await save('pcb.png', await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tab));
}
return {erc,sn,pn,drc,rats,pads};
