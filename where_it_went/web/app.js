const DATA=__DATA__;
const {accts,years,cities,asof}=DATA,NONE='未分类',NOW=years.at(-1);
// 类别在内部一律用中文名，只在显示时换成英文
const EN=DATA.lang==='en',L=(zh,en)=>EN?en:zh,C=L('，',', '),nm=c=>DATA.names[c]||c,MON='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
if(EN){document.documentElement.lang='en';document.title='Where it went'}
const TX=DATA.tx.map(([d,a,c,b,raw,v,p])=>({d,ym:d.slice(0,7),y:d.slice(0,4),a,c,g:DATA.subs[c]||c,b,raw,v,p}));
const HASH=location.hash.slice(1),S={y:years.includes(HASH)?HASH:null,a:null,q:'',n:2};
// 账户颜色写在账本的 accounts.toml；同一家银行用同一色系、只差深浅，叠在一起才好认
const TONE=accts.map(a=>a.color);
const CAT={'购车、车贷与维修':[255,'M4 16v-4l2-5h12l2 5v4M4 12h16M4 16h16v2h-3v-2M7 16v2H4v-2'],'汇款':[312,'M4 9h15l-4-4M20 15H5l4 4'],'Zelle 转账':[92,'M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M3 19c0-3 3-5 6-5s6 2 6 5M15 10h6M19 8l2 2-2 2'],'超市与食品':[132,'M3 5h2l2 10h10l2-7H6M9 19h.01M16 19h.01'],'租车':[212,'M14.500 9.500a4.500 4.500 0 1 0-4 4L12 15h2v2h2v2h4v-3l-6-6M8 9h.01'],'ATM 取现':[165,'M3 7h18v10H3zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4M6 12h.01M18 12h.01'],'网购与购物':[352,'M5 8h14l1 12H4zM9 8V7a3 3 0 0 1 6 0v1'],'软件与订阅':[285,'M4 5h16v11H4zM9 20h6M12 16v4'],'税费与政府收费':[48,'M4 10l8-5 8 5zM6 10v7M10 10v7M14 10v7M18 10v7M4 19h16'],'保险':[238,'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 12l2 2 4-4'],'旅行与出行':[195,'M3 13l18-8-6 16-3-7z'],'餐饮':[25,'M7 4v6a2 2 0 0 0 2 2v8M5 4v5M9 4v5M17 20v-6h-2V8c0-2 1-4 2-4z'],'油费与路途补给':[82,'M5 20V5h8v15M4 20h10M7 9h4M13 11h2v5a2 2 0 0 0 4 0V9l-3-3'],'寄递':[64,'M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8'],'法律服务':[328,'M12 4v16M7 20h10M5 7h14M5 7l-2 6h4zM19 7l-2 6h4z'],'医疗与视力':[10,'M12 20C5 15 3 12 3 9a4 4 0 0 1 9-2 4 4 0 0 1 9 2c0 3-2 6-9 11z'],'通讯与网络':[180,'M4 10a12 12 0 0 1 16 0M7 13.500a7 7 0 0 1 10 0M10 17a3 3 0 0 1 4 0'],'银行手续费与利息':[102,'M7 17L17 7M8 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2M16 17a1 1 0 1 0 0-2 1 1 0 0 0 0 2'],[NONE]:[45,'M4 6h16v12H4zM4 10h16']};
for(const c in DATA.subs)CAT[c]=CAT[DATA.subs[c]];
const WIDE=()=>innerWidth>=1400,$=i=>document.getElementById(i),hue=c=>(CAT[c]||[220])[0];
const fmt=v=>(v<0?'−':'')+'$'+(Math.abs(v)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),R=v=>(v<0?'−':'')+'$'+Math.round(Math.abs(v)/100).toLocaleString('en-US'),K=v=>v>=99950?(v/1e5).toFixed(1)+'k':String(Math.round(v/100));
const sum=l=>l.reduce((s,t)=>s+t.v,0),day=d=>L(`${+d.slice(5,7)}月${+d.slice(8)}日`,`${MON[d.slice(5,7)-1]} ${+d.slice(8)}`),long=d=>L(d.slice(0,4)+'年'+day(d),day(d)+', '+d.slice(0,4)),full=d=>S.y?day(d):long(d),cnt=(n,w='purchase')=>L(`${n} 笔`,`${n} ${w}${n===1?'':'s'}`),card=i=>[accts[i].name,accts[i].no].filter(Boolean).join(' ');
const by=(l,k)=>{const g=new Map;for(const t of l){if(!g.has(t[k]))g.set(t[k],[]);g.get(t[k]).push(t)}return [...g].map(([k,l])=>({k,l,v:sum(l)})).sort((a,b)=>b.v-a.v)};
function el(tag,p={},...kids){const n=document.createElement(tag);for(const k in p){if(p[k]==null)continue;k in n&&k!=='style'?n[k]=p[k]:n.setAttribute(k,p[k])}n.append(...kids.flat().filter(x=>x!=null&&x!==false));return n}
function sv(tag,p={},...kids){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in p)n.setAttribute(k,p[k]);n.append(...kids);return n}
const ico=c=>sv('svg',{class:'i',viewBox:'0 0 24 24','aria-hidden':'true'},sv('path',{d:(CAT[c]||CAT[NONE])[1]}));
const N=(t,c='')=>el('span',{className:'n '+c},t),mine=t=>S.a==null||t.a===S.a,pick=()=>TX.filter(t=>(!S.y||t.y===S.y)&&mine(t));
const li=(k,v,f)=>el('button',{className:'li',title:k,onclick:f},el('span',{className:'cut'},k),N(v)),ttl=(t,f)=>el('h2',{},el('button',{className:'ttl',onclick:f},t)),head=(t,s,f)=>el('div',{className:'head'},ttl(t,f),s&&N(s));
const set=p=>{Object.assign(S,p,{n:2});render()};

// 银行卡顺序存在本机浏览器，按账户名记，新增账户自动排在后面
const KEY='bills-card-order',idOf=i=>card(i);
let order=(()=>{let s=[];try{s=JSON.parse(localStorage.getItem(KEY))||[]}catch{}const at=i=>{const p=s.indexOf(idOf(i));return p<0?1e3+i:p};return accts.map((_,i)=>i).sort((a,b)=>at(a)-at(b))})();
function reorder(vis){const spots=order.map((i,p)=>vis.includes(i)?p:-1).filter(p=>p>=0),o=[...order];spots.forEach((p,j)=>o[p]=vis[j]);order=o;try{localStorage.setItem(KEY,JSON.stringify(o.map(idOf)))}catch{}render()}

function hero(l){
  const v=sum(l),mon=+asof.slice(5,7),f=[];
  const add=(k,x)=>f.push(el('div',{className:'st'},el('span',{className:'k'},k),el('b',{className:'n'},x)));let cmp=null;
  if(S.y===NOW)add(L(`${mon}月到目前`,`${MON[mon-1]} so far`),R(sum(l.filter(t=>t.ym===asof.slice(0,7)))));
  const span=S.y?(S.y===NOW?mon:12):(years.length-1)*12+mon;add(L('平均每月','Monthly average'),R(v/span));
  const i=years.indexOf(S.y);if(i>0){const p=sum(TX.filter(t=>t.y===years[i-1]&&mine(t)&&(S.y!==NOW||t.d.slice(5)<=asof.slice(5))));if(p>0){const mx=Math.max(p,v),line=(y,x,on)=>el('div',{className:on?'on':''},N(y),el('i',{style:`width:${Math.max(x/mx*100,1).toFixed(1)}%`}),N(R(x)));cmp=el('div',{className:'cmp'},el('p',{},el('span',{className:'k'},L((S.y===NOW?'比去年同期':`比 ${years[i-1]}年`)+(v>=p?'多':'少'),(v>=p?'Above ':'Below ')+(S.y===NOW?'this time last year':years[i-1])+' by')),el('b',{className:'n'},R(Math.abs(v-p)))),line(S.y,v,1),line(years[i-1],p))}}
  add(L('笔数','Transactions'),l.length.toLocaleString());const rf=-sum(l.filter(t=>t.v<0));if(rf&&f.length<3)add(L('退款','Refunds'),R(rf));
  const mk=y=>[...Array(12)].map((_,i)=>{const k=l.filter(t=>t.ym===`${y}-${String(i+1).padStart(2,'0')}`),r=k.filter(t=>t.v>0);return{y,i,k,v:sum(k),b:r.length?r.reduce((a,b)=>b.v>a.v?b:a):null}});
  const ys=S.y?[S.y]:[...years].reverse(),M=ys.map(mk),mx=Math.max(...M.flat().map(m=>m.v),1),H=WIDE()?S.y?108:46:S.y?(innerWidth<=640?128:150):80;
  const row=ms=>el('div',{className:'ms'},ms.map(m=>{const seg=order.map(a=>({a,v:sum(m.k.filter(t=>t.a===a))})).filter(x=>x.v>0);
    return el('button',{title:seg.map(x=>card(x.a)+' '+fmt(x.v)).join('\n'),'aria-label':L(`${m.y}年${m.i+1}月`,`${MON[m.i]} ${m.y}`)+' '+fmt(m.v),onclick:()=>month(`${m.y}-${String(m.i+1).padStart(2,'0')}`)},el('span',{className:'bars'},N(m.v>0?(S.y&&innerWidth>640?R(m.v):K(m.v)):'','v'),el('span',{className:'col'},seg.map(x=>el('i',{'data-a':x.a,style:`height:${(x.v/mx*H).toFixed(1)}px`})))),el('b',{},innerWidth>640&&(EN||S.y)?L(`${m.i+1}月`,MON[m.i]):m.i+1),el('small',{className:'cut'},m.b?m.b.b:''))}));
  return el('section',{className:'box hero o1'+(S.y?'':' multi')},el('div',{className:'sumrow'},el('div',{},el('div',{className:'mute'},L((S.y?S.y+'年':'全部')+(S.a==null?'支出':'，'+card(S.a)),S.a==null?(S.y?`Spent in ${S.y}`:'Total spent'):`${card(S.a)}, ${S.y||'all years'}`)),el('div',{className:'n big'},fmt(v))),el('div',{className:'facts'},cmp,f)),
    S.y?row(M[0]):M.map((ms,j)=>el('div',{className:'yr'},el('button',{onclick:()=>set({y:ys[j]})},el('b',{},ys[j]),N(fmt(sum(ms.flatMap(m=>m.k))))),row(ms))));
}
function wallet(){
  const l=TX.filter(t=>!S.y||t.y===S.y),tot=sum(l),vis=order.filter(i=>i===S.a||l.some(t=>t.a===i)),box=el('div',{className:'stack'+(S.a==null?'':' any')});
  const STEP=62;let skip=false;
  const move=(from,to)=>{const o=[...vis];o.splice(to,0,o.splice(from,1)[0]);reorder(o)};
  vis.forEach((i,p)=>{const v=sum(l.filter(t=>t.a===i));
    const grip=el('span',{className:'grip','aria-hidden':'true'},sv('svg',{viewBox:'0 0 16 16'},...[3,8,13].flatMap(y=>[5,11].map(x=>sv('circle',{cx:x,cy:y,r:1.5})))));
    const b=el('button',{className:'bank','aria-pressed':S.a===i,'aria-label':`${card(i)} ${fmt(v)}`+L('，点按只看这张卡，拖动或按 Alt 加上下键调整顺序','. Click to see only this card. Drag, or press Alt with the up and down keys, to reorder'),'data-a':i,style:`--c:${TONE[i]}`},el('span',{className:'t'},grip,el('span',{className:'nm'},accts[i].name,accts[i].no&&el('small',{},accts[i].no)),el('span',{className:'am'},N(fmt(v)),tot>0&&el('small',{},`${(v/tot*100).toFixed(v/tot<.01?1:0)}%`))),el('span',{className:'foot'},N(accts[i].no?'•••• '+accts[i].no:'','pan')));
    b.onclick=()=>{if(skip){skip=false;return}set({a:S.a===i?null:i})};
    b.onkeydown=e=>{const d=e.altKey&&{ArrowUp:-1,ArrowDown:1}[e.key];if(d&&vis[p+d]!=null){e.preventDefault();move(p,p+d);document.querySelector(`[data-a="${i}"]`).focus()}};
    // 鼠标整张卡都能拖，触屏只从左侧小点拖，避免妨碍页面滚动
    b.onpointerdown=e=>{if(e.button||(e.pointerType!=='mouse'&&!e.target.closest('.grip')))return;skip=false;const y0=e.clientY+scrollY;let on=false,to=p;const all=[...box.children];
      const mv=e=>{const dy=e.clientY+scrollY-y0;if(!on){if(Math.abs(dy)<6)return;on=true;b.setPointerCapture(e.pointerId);b.classList.add('drag')}
        to=Math.max(0,Math.min(vis.length-1,p+Math.round(dy/STEP)));b.style.transform=`translateY(${dy}px)`;all.forEach((n,j)=>{if(n!==b)n.style.transform=j>p&&j<=to?`translateY(${-STEP}px)`:j<p&&j>=to?`translateY(${STEP}px)`:''})};
      const end=e=>{b.removeEventListener('pointermove',mv);b.removeEventListener('pointerup',end);b.removeEventListener('pointercancel',end);document.removeEventListener('pointermove',mv);if(!on)return;skip=true;setTimeout(()=>skip=false);b.classList.remove('drag');all.forEach(n=>n.style.transform='');if(e.type==='pointerup'&&to!==p)move(p,to)};
      b.addEventListener('pointermove',mv);b.addEventListener('pointerup',end);b.addEventListener('pointercancel',end)};
    const peek=on=>{document.querySelector('.hero').classList.toggle('peek',on);document.querySelectorAll('.ms i').forEach(n=>n.classList.toggle('lit',on&&+n.dataset.a===i))};b.onpointerenter=e=>{if(e.pointerType==='mouse'&&S.a==null)peek(true)};b.onpointerleave=()=>peek(false);b.ondragstart=()=>false;box.append(b)});
  return el('section',{className:'o2'},box,S.a!=null&&el('p',{style:'margin-top:14px;text-align:center'},el('button',{className:'all',onclick:()=>set({a:null})},L('看全部银行卡','Show all cards'))));
}
// 首屏只放大组，组内的类别列在卡片里；图标和颜色取组里第一个类别的
const GROUPS=[['Zelle 转账','Zelle 转账'],['买车与养车','购车、车贷与维修','油费与路途补给','保险'],['租车与旅行','租车','旅行与出行'],['超市与餐饮','超市与食品','餐饮'],['汇款与取现','汇款','ATM 取现'],['税费与法律','税费与政府收费','法律服务','银行手续费与利息'],['购物与日常','网购与购物','寄递','医疗与视力'],['软件与通讯','软件与订阅','通讯与网络']];
const grp=c=>GROUPS.find(g=>g.includes(DATA.subs[c]||c,1))||[nm(c),c];
const packs=l=>{const m=new Map;for(const x of by(l,'c')){const g=grp(x.k);if(!m.has(g[0]))m.set(g[0],{k:nm(g[0]),c:g[1],l:[],v:0,subs:[]});const o=m.get(g[0]);o.l.push(...x.l);o.v+=x.v;o.subs.push(x)}return [...m.values()].sort((a,b)=>b.v-a.v)};
const unit=l=>l.every(t=>t.c==='Zelle 转账')?'人':'家';
// 同一类别拆出的几个子类色相依次错开，次序固定，不随金额变
const tint=c=>{const p=DATA.subs[c];return p?hue(c)+26*Object.keys(DATA.subs).filter(k=>DATA.subs[k]===p).indexOf(c):hue(c)};
function tile(k,c,h,l,tot,rows,u){const f=()=>view(k,l),v=sum(l),n=rows.length>4?3:4;
  return el('div',{className:'cat',style:`--h:${h}`},el('button',{className:'top',onclick:f},el('span',{className:'ti'},ico(c),el('span',{},k),el('em',{className:'n'},(v/tot*100).toFixed(0)+'%')),N(R(v))),el('div',{className:'ls'},rows.slice(0,n).map(s=>li(nm(s.k),R(s.v),()=>view(nm(s.k),s.l))),rows.length>4&&li(L(`其他 ${rows.length-3} ${u}`,`${rows.length-3} more`),R(sum(rows.slice(3).flatMap(s=>s.l))),f)));
}
function cats(l){
  const g=packs(l).filter(x=>x.v>0),tot=sum(l);if(!g.length)return el('section',{className:'box o3'},L('没有支出。','No spending.'));
  return el('section',{className:'cats o3'+(WIDE()&&[4,7,8].includes(g.length)?' four':'')},g.map(x=>groupTile(x,tot)));
}
const groupTile=(x,tot)=>x.subs.length>1?tile(x.k,x.c,hue(x.c),x.l,tot,x.subs,'类'):tile(x.k,x.c,hue(x.c),x.l,tot,by(x.l,'b'),unit(x.l));
function slip(l,n=30,when=full){const g=l.filter(t=>t.v>0).sort((a,b)=>b.v-a.v);return g.length?el('section',{className:'box slip o4'},head(L('最大的几笔','Largest transactions'),null,()=>sheet(L('从大到小','Largest first'),[summary(g),panel(L('每一笔','All transactions'),40,g.map(t=>({k:t.b,s:full(t.d)+C+card(t.a),v:t.v,f:()=>view(t.b,l.filter(x=>x.b===t.b))})))])),g.slice(0,n).map(t=>el('button',{className:'li',onclick:()=>view(t.b,l.filter(x=>x.b===t.b))},el('span',{className:'cut'},t.b,el('small',{},when(t.d)+C+card(t.a))),N(fmt(t.v))))):null}
function eat(l){
  const e=l.filter(t=>['超市与食品','餐饮'].includes(t.g)),buy=e.filter(t=>t.v>0),shop=buy.filter(t=>t.g==='超市与食品').length;if(!buy.length)return null;
  const g=by(buy,'b').sort((a,b)=>b.l.length-a.l.length||b.v-a.v).slice(0,8),mx=g[0].l.length;
  return el('section',{className:'box eat o6'},head(L('吃饭','Food'),R(sum(e)),()=>view(L('吃饭','Food'),e)),el('p',{},L(`买菜 ${shop} 次，在外面吃 ${buy.length-shop} 次`,`${shop} grocery trips, ${buy.length-shop} meals out`)),el('div',{className:'plates'},g.map(x=>el('button',{className:'plate',style:`--d:${Math.round(86+60*Math.sqrt(x.l.length/mx))}px`,'aria-label':`${x.k} ${L(x.l.length+' 次',cnt(x.l.length))} ${fmt(x.v)}`,onclick:()=>view(x.k,x.l)},N(x.l.length),el('span',{},x.k),el('small',{className:'n'},R(x.v))))));
}
function travel(l){
  const g=by(l.filter(t=>t.p>=0&&t.v>0),'p').map(x=>({...x,c:cities[x.k]})).sort((a,b)=>b.l.length-a.l.length);if(!g.length)return null;
  const cn=x=>x.c.n+C+x.c.s,cs=L(`${g.length} 座城市`,g.length===1?'1 city':`${g.length} cities`);
  const st=new Set(g.map(x=>x.c.s)),mx=g[0].l.length,s=sv('svg',{id:'map',role:'group','aria-label':L('花过钱的城市，可缩放','Cities where you spent money. Zoomable')},sv('path',{class:'us',d:DATA.map}));
  const olds=[];if(S.y)for(const p of new Set(TX.filter(t=>t.p>=0&&t.v>0&&t.y!==S.y).map(t=>t.p))){const n=sv('circle',{class:'old',cx:cities[p].x,cy:cities[p].y});olds.push(n);s.append(n)}
  const rad=x=>6+22*Math.sqrt(x.l.length/mx),dots=[],V={k:1,x:500,y:285},MAX=30;let moved=false;
  for(const x of g){const n=sv('circle',{cx:x.c.x,cy:x.c.y},sv('title',{},cn(x)+C+cnt(x.l.length)));n.onclick=()=>{if(!moved)view(cn(x),x.l)};dots.push(n);s.append(n)}
  const names=sv('g');s.append(names);
  const btn=(t,a,f)=>el('button',{'aria-label':a,onclick:f},t),plus=btn('+',L('放大','Zoom in'),()=>zoom(1.8,V.k===1?at0():V)),minus=btn('−',L('缩小','Zoom out'),()=>zoom(1/1.8)),home=btn(L('全图','Reset'),L('回到全图','Show the whole map'),()=>{Object.assign(V,{k:1,x:500,y:285});draw()});
  // 圆点和字保持屏幕大小不变，放大后挤在一起的城市会分开，名字也随之多显示
  // 从全图放大时对准笔数最多的城市，中心直接移过去
  const at0=()=>{V.x=g[0].c.x;V.y=g[0].c.y;return V};
  function draw(){const u=1/V.k,w=960*u,h=640*u;V.x=Math.max(20+w/2,Math.min(980-w/2,V.x));V.y=Math.max(-35+h/2,Math.min(605-h/2,V.y));const X=V.x-w/2,Y=V.y-h/2;
    s.setAttribute('viewBox',`${X} ${Y} ${w} ${h}`);s.classList.toggle('in',V.k>1);olds.forEach(n=>n.setAttribute('r',4*u));dots.forEach((n,i)=>n.setAttribute('r',rad(g[i])*u));
    const fs=innerWidth<=640?36:25,put=[],kids=[];for(const x of g){if(V.k===1&&(put.length>=5||x.l.length<3))continue;const cx=(x.c.x-X)/u,cy=(x.c.y-Y)/u;if(cx<0||cx>960||cy<0||cy>640)continue;const tw=x.c.n.length*fs*.56,left=cx+rad(x)+8+tw>950,x0=left?cx-rad(x)-8-tw:cx+rad(x)+8,b=[x0,cy-fs*.7,x0+tw,cy+fs*.7];if(put.some(q=>b[0]<q[2]&&b[2]>q[0]&&b[1]<q[3]&&b[3]>q[1]))continue;put.push(b);
      kids.push(sv('text',{x:x.c.x+(left?-1:1)*(rad(x)+8)*u,y:x.c.y+fs*.33*u,'text-anchor':left?'end':'start','font-size':fs*u,'stroke-width':6*u},x.c.n))}
    names.replaceChildren(...kids);plus.disabled=V.k>=MAX;minus.disabled=home.disabled=V.k===1}
  const at=(x,y)=>new DOMPoint(x,y).matrixTransform(s.getScreenCTM().inverse());
  function zoom(f,p=V){const k=Math.max(1,Math.min(MAX,V.k*f)),r=V.k/k;V.x=p.x+(V.x-p.x)*r;V.y=p.y+(V.y-p.y)*r;V.k=k<1.02?1:k;draw()}
  // 正在滚动页面时经过地图不缩放；已经是全图时向下滚照常滚动页面
  s.addEventListener('wheel',e=>{if(performance.now()-lastScroll<350||(e.deltaY>0&&V.k===1)||(e.deltaY<0&&V.k>=MAX))return;e.preventDefault();zoom(Math.exp(-Math.max(-120,Math.min(120,e.deltaY))*.0025),at(e.clientX,e.clientY))},{passive:false});
  const pt=new Map;s.onpointerdown=e=>{if(e.button)return;if(!pt.size)moved=false;pt.set(e.pointerId,[e.clientX,e.clientY])};
  s.onpointermove=e=>{const o=pt.get(e.pointerId);if(!o)return;const q=[e.clientX,e.clientY];
    if(pt.size===2){const z=[...pt].find(([id])=>id!==e.pointerId)[1],d=a=>Math.hypot(a[0]-z[0],a[1]-z[1]);moved=true;zoom(d(q)/Math.max(d(o),1),at((q[0]+z[0])/2,(q[1]+z[1])/2))}
    else if(V.k>1){if(!moved&&Math.hypot(q[0]-o[0],q[1]-o[1])<5)return;if(!moved){moved=true;s.setPointerCapture(e.pointerId)}const a=at(...o),b=at(...q);V.x+=a.x-b.x;V.y+=a.y-b.y;draw()}
    pt.set(e.pointerId,q)};
  s.onpointerup=s.onpointercancel=e=>pt.delete(e.pointerId);s.onpointerleave=e=>{if(!s.hasPointerCapture(e.pointerId))pt.delete(e.pointerId)};s.ondblclick=e=>zoom(2,at(e.clientX,e.clientY));draw();
  return el('section',{className:'box go grow o5'},el('div',{className:'head'},ttl(cs+(st.size>1?L(`，${st.size} 个州`,`, ${st.size} states`):L(`，都在${[...st][0]}`,`, ${[...st][0]}`)),()=>sheet(L('去过的城市','Cities'),[summary(g.flatMap(x=>x.l)),panel(cs,230,[...g].sort((a,b)=>b.v-a.v).map(x=>({k:x.c.n,s:x.c.s+C+cnt(x.l.length),v:x.v,f:()=>view(cn(x),x.l)})))])),S.y&&el('span',{className:'mute'},L('棕色点是其他年份','Brown dots are other years'))),el('div',{className:'mapw'},s,el('div',{className:'zoom'},plus,minus,home)),el('div',{},g.slice(0,9).map(x=>li(x.c.n,cnt(x.l.length),()=>view(cn(x),x.l)))));
}
function soft(l){const s=l.filter(t=>t.g==='软件与订阅'),g=by(s,'b').filter(x=>x.v>0);return g.length?el('section',{className:'box soft o7'},head(L('软件与订阅','Subscriptions'),R(sum(s)),()=>view(nm('软件与订阅'),s)),g.slice(0,12).map((x,i)=>el('button',{className:'app',style:`--h:${(248+i*47)%360}`,onclick:()=>view(x.k,x.l)},el('i',{'aria-hidden':'true'},x.k[0].toUpperCase()),el('b',{className:'cut'},x.k),N(fmt(x.v))))):null}

const row=t=>el('div',{className:'tx',style:`--h:${hue(t.c)}`},el('span',{className:'ic'},ico(t.c)),el('span',{className:'w'},el('b',{className:'cut',title:t.raw},t.b),el('small',{className:'cut'},el('span',{className:'dot',style:`background:${TONE[t.a]}`}),day(t.d)+C+card(t.a))),N(t.v<0?L('退 ','Refund ')+fmt(-t.v):fmt(t.v),t.v<0?'ref':''));
const latest=(a,b)=>b.d.localeCompare(a.d)||b.v-a.v;
function drawList(){
  const q=S.q.trim().toLowerCase(),l=pick().filter(t=>!q||(t.b+' '+t.raw+' '+nm(t.c)+' '+nm(t.g)+' '+nm(grp(t.c)[0])+' '+card(t.a)).toLowerCase().includes(q)).sort(latest),g=by(l,'ym').sort((a,b)=>b.k.localeCompare(a.k)),n=q?g.length:S.n;
  $('cnt').textContent=q?L(`找到 ${l.length} 笔`,`${l.length} found`)+C+fmt(sum(l)):'';
  $('list').replaceChildren(...g.slice(0,n).map(m=>el('div',{className:'mon'},el('div',{className:'side'},el('b',{},ymText(m.k)),N(fmt(m.v))),el('div',{className:'txs'},m.l.map(row)))),...(g.length>n?[el('button',{className:'more',onclick:()=>{S.n+=3;drawList()}},L(`再看更早的，还有 ${g.length-n} 个月`,`Show earlier, ${g.length-n} more month${g.length-n===1?'':'s'}`))]:[]));
}
// 悬空卡片里再点进下一层时记住上一层和滚动位置，可以返回；翻到相邻月份不算新的一层
const hist=[];
function sheet(title,kids,nav,swap){const d=$('dlg'),s=$('sh');if(!d.open)hist.length=0;else if(!swap)hist.push([[...s.childNodes],d.scrollTop]);
  const back=()=>{const [k,y]=hist.pop();s.replaceChildren(...k);d.scrollTop=y},rd=(t,a,f,c='')=>el('button',{className:'rd '+c,'aria-label':a,title:a,disabled:!f,onclick:f},t);
  s.replaceChildren(el('div',{className:'mb'},hist.length>0&&rd('↩',L('返回上一层','Back'),back),nav&&rd('‹',L('上个月','Previous month'),nav[0]),el('h2',{},title),nav&&rd('›',L('下个月','Next month'),nav[1]),rd('×',L('关闭','Close'),()=>d.close(),'x')),...kids.filter(Boolean));
  if(!d.open){const h=document.documentElement;h.style.setProperty('--sb',innerWidth-h.clientWidth+'px');d.showModal()}d.scrollTop=0}
const ymText=k=>L(`${k.slice(0,4)}年${+k.slice(5)}月`,`${MON[k.slice(5)-1]} ${k.slice(0,4)}`),ymAdd=(k,n)=>{const i=k.slice(0,4)*12+ +k.slice(5)-1+n;return `${Math.floor(i/12)}-${String(i%12+1).padStart(2,'0')}`};
// 总额一块：同一个月按天画柱，跨月按月画柱，柱子都能点
function summary(l,title,facts=[]){
  const v=sum(l),rf=-sum(l.filter(t=>t.v<0)),ks=[...new Set(l.map(t=>t.ym))].sort(),one=ks.length<2,f=[...facts,[L('笔数','Transactions'),l.length.toLocaleString()]];if(rf)f.push([L('退款','Refunds'),R(rf)]);
  let bars=[];if(one){const k=ks[0],n=new Date(+k.slice(0,4),+k.slice(5),0).getDate();if(new Set(l.map(t=>t.d)).size>1)bars=[...Array(n)].map((_,i)=>({t:i+1,k:`${k}-${String(i+1).padStart(2,'0')}`,n:day(`${k}-${String(i+1).padStart(2,'0')}`)}))}
  else for(let k=ks[0];k<=ks.at(-1);k=ymAdd(k,1))bars.push({t:k.slice(5)==='01'||k===ks[0]?L(`${k.slice(2,4)}年${+k.slice(5)}月`,`${MON[k.slice(5)-1]} ’${k.slice(2,4)}`):L(+k.slice(5)+'月',MON[k.slice(5)-1]),k,n:ymText(k)});
  for(const b of bars){b.l=l.filter(t=>(one?t.d:t.ym)===b.k);b.v=sum(b.l)}
  // 每根柱子够宽就全部标数，只有手机这类窄屏才只标最大的几根
  const roomy=(Math.min(1240,innerWidth-72)-110)/bars.length>=27,lab=v=>v<0?'−'+K(-v):v<50?'<1':K(v);
  const mx=Math.max(...bars.map(b=>b.v),1),many=bars.length>12,small=innerWidth<=640,big=[...bars].sort((a,b)=>b.v-a.v).reduce((o,b)=>o.length<(small?2:6)&&o.every(x=>Math.abs(bars.indexOf(x)-bars.indexOf(b))>(small?3:1))?[...o,b]:o,[]),H=small?66:86,step=!many?1:small?(one?5:6):bars.length>18&&!one?3:1;
  return el('section',{className:'box hero'},el('div',{className:'sumrow'},el('div',{className:'n big'},fmt(v)),el('div',{className:'facts'},f.map(([k,x])=>el('div',{className:'st'},el('span',{className:'k'},k),el('b',{className:'n'},x))))),
    bars.length>1&&el('div',{className:'ms'+(many?' many':'')},bars.map((b,i)=>el('button',{title:`${b.n} ${fmt(b.v)}`,'aria-label':`${b.n} ${fmt(b.v)}`,disabled:!b.l.length,onclick:()=>view(title?title+C+b.n:b.n,b.l)},el('span',{className:'bars'},N(b.v&&(roomy||(b.v>0&&(!many||big.includes(b))))?lab(b.v):'','v'),el('span',{className:'col',style:`height:${b.v>0?Math.max(b.v/mx*H,2).toFixed(1):b.l.length?2:0}px;min-height:0`})),el('b',{},(one?(i===0||(i+1)%step===0||step===1):i%step===0)?b.t:'\u00a0')))));
}
function panel(title,h,rows){const mx=Math.max(...rows.map(r=>r.v),1);return el('section',{className:'pan2',style:`--h:${h};margin-top:14px`},el('h2',{},title),el('div',{className:'cols',style:`--s:${rows.some(r=>r.s.length>14)?250:rows.some(r=>r.s.length>6)?170:110}px`},rows.map(r=>el('button',{className:'pr',onclick:r.f},el('span',{className:'cut'},r.k),el('small',{},r.s),N(r.v<0?L('退 ','Refund ')+fmt(-r.v):fmt(r.v)),el('i',{style:`width:${Math.max(r.v/mx*100,.8).toFixed(1)}%`})))))}
// 按内容决定分到哪一层：几个大类就分大类，一个大类就分子类，一个子类就分商家
function view(title,l,{facts,nav,swap,base}={}){
  const g=packs(l),subs=by(l,'c'),shops=by(l,'b'),tot=Math.max(sum(l),1),u=unit(l),single=new Set(l.map(t=>t.ym)).size<2;
  const tiles=g.length>1?g.map(x=>groupTile(x,tot)):subs.length>1?subs.map(x=>tile(nm(x.k),x.k,tint(x.k),x.l,tot,by(x.l,'b'),unit(x.l))):null;
  let mid=null;if(tiles){const cards=tiles.length,wide=l.length>5,cols=innerWidth<=640||cards===4&&wide?2:cards===7?4:3,r=Math.ceil(cards/cols);mid=el('div',{className:'two'+(wide?'':' one')},el('section',{className:'cats'+(innerWidth<=640?'':cols===2?' duo':cards===7||(cards===4&&innerWidth>1080)?' four':'')},tiles),wide&&slip(l,r<2?3:r<3?6:9,single?day:d=>L(d.slice(2,4)+'年'+day(d),long(d))))}
  else if(shops.length>1)mid=panel(L(`${shops.length} ${u==='人'?'个收款人':'个商家'}`,`${shops.length} ${u==='人'?'payees':'merchants'}`),tint(subs[0].k),shops.map(x=>({k:x.k,s:cnt(x.l.length,u==='人'?'payment':'purchase'),v:x.v,f:()=>view(x.k,x.l)})));
  const part=single&&g.length>1?g.map(x=>[x.k,x.c,hue(x.c),x.l]):single&&subs.length>1?subs.map(x=>[nm(x.k),x.k,tint(x.k),x.l]):null;
  const list=part?part.map(([k,c,h,a])=>el('div',{className:'mon tone',style:`--h:${h}`},el('div',{className:'side'},ico(c),el('b',{},k),N(fmt(sum(a)))),el('div',{className:'txs'},[...a].sort(latest).map(row))))
    :by([...l].sort(latest),'ym').sort((a,b)=>b.k.localeCompare(a.k)).map(m=>el('div',{className:'mon'},el('div',{className:'side'},el('b',{},ymText(m.k)),N(fmt(m.v))),el('div',{className:'txs'},m.l.map(row))));
  sheet(title,[summary(l,base===undefined?title:base,facts),mid,el('h3',{},L('每一笔','All transactions')),...list],nav,swap);
}
function month(k,swap){const at=k=>TX.filter(t=>t.ym===k&&mine(t)),l=at(k),p=ymAdd(k,-1),n=ymAdd(k,1),all=TX.filter(mine).map(t=>t.ym).sort(),d=sum(l)-sum(at(p)),go=q=>q>=all[0]&&q<=all.at(-1)?()=>month(q,true):null,t=ymText(k)+(S.a==null?'':C+card(S.a)),nav=[go(p),go(n)];
  if(!l.length)return sheet(t,[el('p',{style:'padding:30px 4px'},L('这个月没有支出。','No spending this month.'))],nav,swap);
  view(t,l,{facts:at(p).length?[[d>=0?L('比上个月多','Above last month by'):L('比上个月少','Below last month by'),R(Math.abs(d))]]:[],nav,swap,base:''})}
$('dlg').onclick=e=>{if(e.target===$('dlg'))$('dlg').close()};
const HUES=['#0b6b4f','#743a7e','#006b7a','#8a5200','#51408f'],accent=()=>S.y?HUES[years.indexOf(S.y)%HUES.length]:'#294795';
function render(){document.documentElement.style.setProperty('--ac',accent());
  const l=pick(),y=scrollY;
  // 英文界面只留标志里的图形，名字另写
  const logo=()=>{const s=$('logo').content.firstElementChild.cloneNode(true);if(!EN)return[s];s.setAttribute('viewBox','0 0 512 512');s.setAttribute('aria-hidden','true');return[s,'Where it went']};
  $('app').replaceChildren(el('nav',{className:'bar','aria-label':L('年份','Year')},el('h1',{},...logo()),[null,...[...years].reverse()].map(k=>el('button',{'aria-pressed':S.y===k,onclick:()=>set({y:k})},k||L('全部','All'))),el('p',{className:'mute'},L('更新到 ','Updated ')+long(asof))),
    el('div',{className:'page'},el('div',{className:'l'},[hero(l),cats(l),travel(l),eat(l)]),el('div',{className:'r'},[wallet(),slip(l),soft(l)])),
    el('div',{className:'txh'},el('div',{},el('h2',{},L('每一笔','All transactions')),el('span',{className:'mute',id:'cnt'})),el('input',{id:'q',type:'search',value:S.q,placeholder:L('搜商家、类别或银行卡','Search merchants, categories or cards'),'aria-label':L('搜商家、类别或银行卡','Search merchants, categories or cards'),oninput:e=>{S.q=e.target.value;drawList()}})),el('div',{id:'list'}));
  fit();drawList();scrollTo(0,y);
}
// 右栏的「最大的几笔」按左栏高度决定列几条，两栏底部对齐
function fit(){const least=WIDE()?5:8;const rows=[...document.querySelectorAll('.page .slip .li')];rows.forEach((n,i)=>n.hidden=i>=least);if(innerWidth<=1080)return;
  const h=c=>[...document.querySelector(c).children].reduce((s,n)=>s+n.offsetHeight+20,0),p=document.querySelector('.page');p.style.alignItems='start';p.classList.add('raw');
  const L=h('.l');for(const n of rows.slice(least)){n.hidden=false;if(h('.r')>L+20){n.hidden=true;break}}p.style.alignItems='';p.classList.remove('raw')}
const band=()=>innerWidth<=640?0:innerWidth<=1080?1:WIDE()?3:2;let was=band();addEventListener('resize',()=>{if(band()!==was){was=band();render()}else fit()});
let lastScroll=-1e4;addEventListener('scroll',()=>lastScroll=performance.now(),{passive:true});
render();
