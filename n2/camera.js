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
const tab=await openDoc(board.pcb.uuid);
const viewer=await eda.dmt_EditorControl.openPcb3DPreview(tab);
if (!viewer)throw Error("No 3D tab");
const wait=ms=>new Promise(r=>setTimeout(r,ms));
await wait(3200);
const initial=await eda.pcb_3DPreview.getCamera();
async function camera(name,tilt,az,roll,dist,scale,orth) {
 const [i,j,r]=[tilt,az,roll].map(v=>v*Math.PI/180);
 const {sin,cos}=Math;
 const p=[20.5/.0508,28.7/.0508,24],v=[sin(i)*sin(j),-sin(i)*cos(j),cos(i)];
 const u=[-cos(i)*sin(j),cos(i)*cos(j),sin(i)],right=[cos(j),sin(j),0];
 const xyz=([x,y,z])=>({x,y,z});
 await eda.pcb_3DPreview.setCamera({position:xyz(p.map((k,n)=>k+v[n]*dist)),target:xyz(p),up:xyz(u.map((k,n)=>k*cos(r)+right[n]*sin(r))),scale,isOrth:orth});
 await wait(1700);
 await save(name,await eda.dmt_EditorControl.getCurrentRenderedAreaImage(viewer));
}
await camera("3d.png",30,19,-4,3840,.90,false);
await camera("top.png",0,0,0,3500,.84,true);
await camera("back.png",158,175,4,4050,.84,false);
return {initial,last:await eda.pcb_3DPreview.getCamera()};
