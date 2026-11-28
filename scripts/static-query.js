/* Static Pages point-query adapter. Exact Mollweide coordinates and full-precision COG values.
   This runs only in the static exported version; the original app retains /api/point. */
const R29=6378137, SQ29=Math.sqrt(2);
function forward29(lon,lat){let p=lat*Math.PI/180,t=p;for(let i=0;i<20;i++){let d=(2*t+Math.sin(2*t)-Math.PI*Math.sin(p))/(2+2*Math.cos(2*t));t-=d;if(Math.abs(d)<1e-14)break}return [2*SQ29/Math.PI*R29*(lon*Math.PI/180)*Math.cos(t),SQ29*R29*Math.sin(t)]}
function inverse29(x,y){let t=Math.asin(y/(SQ29*R29));return [x*Math.PI/(2*SQ29*R29*Math.cos(t))*180/Math.PI,Math.asin((2*t+Math.sin(2*t))/Math.PI)*180/Math.PI]}
let lookup29;
async function staticPoint29(lon,lat){
 if(!summary||!cells.length)return {valid:false,reason:'資料仍在載入'};
 if(!lookup29)lookup29=new Map(cells.map(c=>[c[5]+':'+c[6],c]));
 let [x,y]=forward29(lon,lat),t=summary.transform,col=Math.floor((x-t[2])/t[0]),row=Math.floor((y-t[5])/t[4]),c=lookup29.get(row+':'+col);
 if(!c)return {valid:false,reason:'未落在可比較格網；海域、資料範圍外或來源缺值'};
 let l=t[2]+col*t[0],r=l+t[0],top=t[5]+row*t[4],bottom=top+t[4];
 return {valid:true,population:c[2],radiance:c[3],class_id:c[4],row,col,corners:[[l,bottom],[r,bottom],[r,top],[l,top],[l,bottom]].map(p=>inverse29(...p)),year:2020};
}
