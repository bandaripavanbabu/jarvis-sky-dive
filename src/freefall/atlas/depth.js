// Measure the size of each palm independently. Fingertips are excluded from
// the scale measurement so making the pinch itself doesn't trigger zoom.
class DepthGrip{
 constructor(){this.reset()}
 reset(){this.seed=null;this.samples=[];this.lock=false;this.lost=0;this.last=0;this.applied=0;this.value=0;this.until=0}
 measure(p,r){
   const ok=k=>p[k]?.[2]>.14
   if(!ok(0)||!ok(9)||(!ok(5)&&!ok(17)))return null
   const d=(i,j)=>Math.hypot((p[i][0]-p[j][0])*r,p[i][1]-p[j][1])
   const bones=[[0,9],[0,5],[0,13],[0,17],[5,17]].map(([i,j])=>ok(i)&&ok(j)?d(i,j):0)
   const s=Math.max(bones[0],bones[4])
   if(s<.04)return null
   const fingers=[8,12,16,20].filter(ok)
   const curled=fingers.filter(i=>d(i,0)<1.24*s||ok(i-2)&&d(i,0)-d(i-2,0)<.10*s)
   const gap=ok(4)&&ok(8)?d(4,8)/s:Infinity
   const pinch=gap<(this.lock?.54:.38)
   const fist=(!ok(8)||curled.includes(8))&&(curled.length>=3||curled.length===2&&fingers.length===2)
   const v=ok(8)?8:9
   return {x:p[v][0],y:p[v][1],cx:(p[0][0]+p[9][0])/2,cy:(p[0][1]+p[9][1])/2,bones,held:pinch||fist}
 }
 feed(hands,r,t){
   if(t-this.last>350)this.reset()
   const dt=Math.min(90,Math.max(1,t-this.last));this.last=t
   const both=hands.length>=2
   if(both)this.until=t+280
   const found=hands.map(p=>this.measure(p,r)).filter(Boolean).sort((a,b)=>a.cx-b.cx)
   const e={block:both||t<this.until,points:found,delta:0,locked:false}
   if(found.length!==2||!found.every(h=>h.held)){
     // Never apply a zoom or a click to a partial pair.
     this.samples=[];this.lock=false;this.seed=null
     return e
   }
   const span=Math.max(.05,Math.hypot((found[0].cx-found[1].cx)*r,found[0].cy-found[1].cy))
   if(!this.lock){
     this.samples.push({found,span,t})
     if(this.samples.length>=3&&t-this.samples[0].t>=80){
        this.seed=this.samples[Math.floor(this.samples.length/2)]
        this.lock=true;this.value=this.applied=0
     }
     e.locked=this.lock
     return e
   }
   e.locked=true
   const ratio=found.map((h,i)=>{
     const start=this.seed.found[i]
     const lengths=h.bones.map((v,j)=>v&&start.bones[j]?Math.log(start.bones[j]/v):null).filter(v=>v!==null&&Number.isFinite(v)).sort((a,b)=>a-b)
     return lengths[Math.floor(lengths.length/2)]||0
   })
   // A single turning wrist should not change the world scale.
   let pull=ratio[0]*ratio[1]>0?Math.sign(ratio[0])*Math.min(Math.abs(ratio[0]),Math.abs(ratio[1])):0
   const apart=Math.log(span/this.seed.span)
   // A true pull reduces projected hand separation too. Give depth priority.
   if(Math.abs(pull)<.045&&Math.abs(apart)>.14&&Math.abs(ratio[0]-ratio[1])<.15)pull=apart*.64
   const target=Math.sign(pull)*Math.min(1.55,Math.max(0,Math.abs(pull)-.035)*2.95)
   this.value+=(target-this.value)*(-Math.expm1(-dt/82))
   const d=this.value-this.applied
   if(Math.abs(d)>.007){
     e.delta=Math.max(-.125,Math.min(.125,d))
     this.applied+=e.delta
   }
   return e
 }
}
if(typeof module!=='undefined')module.exports=DepthGrip
