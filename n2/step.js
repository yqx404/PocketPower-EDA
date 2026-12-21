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
await openDoc(board.pcb.uuid);
const out=await eda.pcb_ManufactureData.get3DFile('Pocket-N2A','step',['Component Model','Silkscreen','Via','Wire In Signal Layer'],'Outfit',false);
if(!out)throw Error('3D file export returned no model');
await save('Pocket-N2A.step',out);
return {exported:out.name,size:out.size};
