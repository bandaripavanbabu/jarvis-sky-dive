// Pinch, release and drag inside the local viewer.
class HandState {
 constructor(){this.reset()}
 reset(){this.x=this.y=this.tx=this.ty=null;this.last=-Infinity;this.next=0;this.cancel()}
 cancel(){this.anchor=null;this.grip=null;this.openAt=null}
 smooth(old,value,dt){
   if(old===null)return value
   // The filter is continuous for tiny movements. Shorten its time
   // constant for fast sweeps and use capture time, not paint cadence.
   const d=Math.abs(value-old)
   const tau=12+139/(1+(d/.014)**2)
   const gain=-Math.expm1(-Math.min(90,Math.max(1,dt))/tau)
   return old+(value-old)*gain
 }
 feed(a,r,t){
   const dt=t-this.last
   if(dt>250)this.reset()
   else if(dt>135)this.cancel()
   this.last=t
   const ok=i=>a?.[i]?.[2]>.18
   if(![0,5,8,9].every(ok)){this.cancel();return null}
   const dist=(i,j)=>Math.hypot((a[i][0]-a[j][0])*r,a[i][1]-a[j][1])
   const scale=Math.max(dist(0,9),ok(17)?dist(5,17):0)
   if(scale<.05){this.reset();return null}
   const bound=x=>Math.max(.003,Math.min(.997,x))
   const X=i=>bound((a[i][0]-.5)*1.95+.5),Y=i=>bound((a[i][1]-.45)*1.55+.5)
   this.x=this.smooth(this.x,X(8),dt);this.y=this.smooth(this.y,Y(8),dt)
   this.tx=ok(4)?this.smooth(this.tx,X(4),dt):null
   this.ty=ok(4)?this.smooth(this.ty,Y(4),dt):null
   const e={x:this.x,y:this.y,tx:this.tx,ty:this.ty,dx:0,dy:0,mode:'point',events:[],dots:[]}
   if(!ok(4)||!ok(6)||dist(8,0)<.91*scale){this.cancel();return e}
   e.dots.push(a[4])
   const gap=dist(4,8)/scale, confident=a[4][2]>.28&&a[8][2]>.28
   const touch=confident&&gap<=.125
   const px=(X(4)+X(8))/2,py=(Y(4)+Y(8))/2
   if(!this.grip){
     if(gap>.42&&dist(8,0)>scale*1.15&&t>=this.next){
       this.openAt??=t
       if(t-this.openAt>=65)this.anchor={x:e.x,y:e.y,t}
     }else this.openAt=null
     if(this.anchor&&t-this.anchor.t>480)this.anchor=null
     e.pointing=!!this.anchor&&(!ok(12)||!ok(10)||(dist(12,0)-dist(10,0))<.17*scale)
     if(!this.anchor||!touch)return e
     this.grip={...this.anchor,t,px,py,frames:0,confirmed:false,drag:false,dx:0,dy:0}
     this.anchor=null
   }
   const g=this.grip,age=t-g.t
   e.x=g.x;e.y=g.y;e.mode='pinch'
   if(gap>=.38){
     if(confident&&g.confirmed&&!g.drag&&!g.moved&&age>=42&&age<=395)e.events.push('click')
     this.cancel();this.next=t+220;e.mode='release'
     return e
   }
   if(!confident){this.cancel();return e}
   if(touch){
     g.frames++
     if(g.frames>=2&&age>=28)g.confirmed=true
   }
   if(gap>.24){
     g.parted??=t
     if(t-g.parted>105)this.cancel()
     return e
   }
   g.parted=null
   const dx=px-g.px,dy=py-g.py,d=Math.hypot(dx,dy)
   if(d>.042)g.moved=true
   if(!g.confirmed)return e
   if(age>=120&&d>.034)g.drag=true
   if(g.drag){
     e.mode='drag';e.startX=g.x;e.startY=g.y
     e.dx=this.smooth(g.dx,dx,dt)-g.dx;e.dy=this.smooth(g.dy,dy,dt)-g.dy
     g.dx+=e.dx;g.dy+=e.dy
     e.x=bound(g.x+g.dx);e.y=bound(g.y+g.dy)
     e.events.push('rotate')
   }
   return e
 }
}
if(typeof module!=='undefined')module.exports=HandState
