const DATA=__DATA__;
// 选过的语言记在浏览器里，没选过就用账本里写的
const TONGUE='bills-lang';try{DATA.lang=localStorage.getItem(TONGUE)||DATA.lang}catch{}
if(DATA.lang==='en'){const {text,...en}=DATA.en;Object.assign(DATA,en);for(const i in text)[DATA.tx[i][3],DATA.tx[i][4]]=text[i]}
const swap=()=>{try{localStorage.setItem(TONGUE,DATA.lang==='en'?'zh':'en')}catch{}history.replaceState(null,'',here());location.reload()};
const {accts,years,cities,asof}=DATA,NONE='未分类',NOW=years.at(-1);
// 不同货币写在同一张卡片里，各写各的金额。只有总览和明细最上面的合计把两种加在一起，按付款当天的汇率折算，折成美元和折成人民币的各写一个。账本指定按当天汇率算成美元的几笔，o 里留着原来付的人民币
const CURS=['USD','CNY'].filter(c=>accts.some(a=>a.cur===c)||c==='USD'&&DATA.tx.some(t=>t[7]!=null)),SIGN={USD:'$',CNY:'¥'};
// 类别在内部一律用中文名，只在显示时换成英文
const EN=DATA.lang==='en',L=(zh,en)=>EN?en:zh,C=L('，',', '),nm=c=>DATA.names[c]||c,MON='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
if(EN){document.documentElement.lang='en';document.title='Where it went'}
const TX=DATA.tx.map(([d,a,c,b,raw,v,p,o])=>({d,ym:d.slice(0,7),y:d.slice(0,4),a,q:o==null?accts[a].cur:'USD',o,c,g:DATA.subs[c]||c,b,raw,v,p}));
// 手机单独一套版面，分四个标签。看到哪一年、哪个标签都记在地址里，刷新后还在原处
const PH=()=>innerWidth<=640,TABS=[['home',L('总览','Overview'),'M5 20v-8M12 20V4M19 20v-11'],['kinds',L('分类','Categories'),'M4 4h6.500v6.500H4zM13.500 4H20v6.500h-6.500zM4 13.500h6.500V20H4zM13.500 13.500H20V20h-6.500z'],['map',L('地图','Map'),'M12 21c4.700-4.600 7-8.200 7-11a7 7 0 0 0-14 0c0 2.800 2.300 6.400 7 11zM12 12.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5'],['list',L('每一笔','Transactions'),'M9 6h11M9 12h11M9 18h11M4.500 6h.01M4.500 12h.01M4.500 18h.01']];
const HASH=location.hash.slice(1).split('/'),S={y:years.includes(HASH[0])?HASH[0]:null,t:TABS.some(t=>t[0]===HASH[1])?HASH[1]:'home',a:null,q:'',n:2};
const here=()=>'#'+(S.y||'')+(PH()?'/'+S.t:'');
// 账户颜色写在账本的 accounts.toml；同一家银行用同一色系、只差深浅，叠在一起才好认
const TONE=accts.map(a=>a.color);
const CAT={'购车、车贷与维修':[255,'M4 16v-4l2-5h12l2 5v4M4 12h16M4 16h16v2h-3v-2M7 16v2H4v-2'],'汇款':[312,'M4 9h15l-4-4M20 15H5l4 4'],'私人转账':[92,'M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M3 19c0-3 3-5 6-5s6 2 6 5M15 10h6M19 8l2 2-2 2'],'超市与食品':[132,'M3 5h2l2 10h10l2-7H6M9 19h.01M16 19h.01'],'租车':[212,'M14.500 9.500a4.500 4.500 0 1 0-4 4L12 15h2v2h2v2h4v-3l-6-6M8 9h.01'],'ATM 取现':[165,'M3 7h18v10H3zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4M6 12h.01M18 12h.01'],'网购与购物':[352,'M5 8h14l1 12H4zM9 8V7a3 3 0 0 1 6 0v1'],'软件与订阅':[285,'M4 5h16v11H4zM9 20h6M12 16v4'],'税费与政府收费':[48,'M4 10l8-5 8 5zM6 10v7M10 10v7M14 10v7M18 10v7M4 19h16'],'保险':[238,'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 12l2 2 4-4'],'家居与数码':[172,'M4 11l8-7 8 7M6 9.500V20h12V9.500M10 20v-6h4v6'],'旅行与出行':[195,'M3 13l18-8-6 16-3-7z'],'餐饮':[25,'M7 4v6a2 2 0 0 0 2 2v8M5 4v5M9 4v5M17 20v-6h-2V8c0-2 1-4 2-4z'],'油费与路途补给':[82,'M5 20V5h8v15M4 20h10M7 9h4M13 11h2v5a2 2 0 0 0 4 0V9l-3-3'],'寄递':[64,'M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8'],'法律服务':[328,'M12 4v16M7 20h10M5 7h14M5 7l-2 6h4zM19 7l-2 6h4z'],'医疗与视力':[10,'M12 20C5 15 3 12 3 9a4 4 0 0 1 9-2 4 4 0 0 1 9 2c0 3-2 6-9 11z'],'通讯与网络':[180,'M4 10a12 12 0 0 1 16 0M7 13.500a7 7 0 0 1 10 0M10 17a3 3 0 0 1 4 0'],'银行手续费与利息':[102,'M7 17L17 7M8 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2M16 17a1 1 0 1 0 0-2 1 1 0 0 0 0 2'],[NONE]:[45,'M4 6h16v12H4zM4 10h16']};
for(const c in DATA.subs)CAT[c]=CAT[DATA.subs[c]];
const WIDE=()=>innerWidth>=1400,$=i=>document.getElementById(i),hue=c=>(CAT[c]||[220])[0];
const fmt=(v,q=CURS[0])=>(v<0?'−':'')+SIGN[q]+(Math.abs(v)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),R=(v,q=CURS[0])=>(v<0?'−':'')+SIGN[q]+Math.round(Math.abs(v)/100).toLocaleString('en-US');
const sum=l=>l.reduce((s,t)=>s+t.v,0),of=(l,q)=>l.filter(t=>t.q===q),held=l=>CURS.filter(q=>l.some(t=>t.q===q));
// 两种货币放在一起排先后时，按 1 美元合 7 元比实际价值。只用来排序和定条形长短，显示的金额不换算
const both=(l,q)=>l.reduce((s,t)=>s+(t.q===q?t.v:q==='USD'?t.v/DATA.rates[t.d]:t.o!=null?Math.abs(t.o)*Math.sign(t.v):t.v*DATA.rates[t.d]),0);
const PER_USD={USD:1,CNY:7},wt=t=>t.v/PER_USD[t.q],heft=l=>l.reduce((s,t)=>s+wt(t),0);
const part=(s,q)=>el('span',{className:'q'+q},s),pay=(l,f=fmt,qs=held(l))=>qs.map(q=>part(f(sum(of(l,q)),q),q)),payT=(l,f=fmt)=>held(l).map(q=>f(sum(of(l,q)),q)).join(' ');
const day=d=>L(`${+d.slice(5,7)}月${+d.slice(8)}日`,`${MON[d.slice(5,7)-1]} ${+d.slice(8)}`),long=d=>L(d.slice(0,4)+'年'+day(d),day(d)+', '+d.slice(0,4)),full=d=>S.y?day(d):long(d),cnt=(n,w='purchase')=>L(`${n} 笔`,`${n} ${w}${n===1?'':'s'}`),card=i=>[accts[i].name,accts[i].no].filter(Boolean).join(' ');
const by=(l,k)=>{const g=new Map;for(const t of l){if(!g.has(t[k]))g.set(t[k],[]);g.get(t[k]).push(t)}return [...g].map(([k,l])=>({k,l,v:heft(l)})).sort((a,b)=>b.v-a.v)};
function el(tag,p={},...kids){const n=document.createElement(tag);for(const k in p){if(p[k]==null)continue;k in n&&k!=='style'?n[k]=p[k]:n.setAttribute(k,p[k])}n.append(...kids.flat().filter(x=>x!=null&&x!==false));return n}
function sv(tag,p={},...kids){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in p)n.setAttribute(k,p[k]);n.append(...kids);return n}
const ico=c=>sv('svg',{class:'i',viewBox:'0 0 24 24','aria-hidden':'true'},sv('path',{d:(CAT[c]||CAT[NONE])[1]}));
const N=(t,c='')=>el('span',{className:'n '+c+(Array.isArray(t)&&t.length>1?' cash':'')},t),mine=t=>S.a==null||t.a===S.a,pick=()=>TX.filter(t=>(!S.y||t.y===S.y)&&mine(t));
const li=(k,v,f)=>el('button',{className:'li',title:k,onclick:f},el('span',{className:'cut'},k),N(v)),ttl=(t,f)=>el('h2',{},el('button',{className:'ttl',onclick:f},t)),head=(t,s,f)=>el('div',{className:'head'},ttl(t,f),s&&N(s));
const set=p=>{Object.assign(S,p,{n:2});render()};

// 银行卡顺序存在本机浏览器，按账户名记，新增账户自动排在后面
const KEY='bills-card-order',idOf=i=>card(i);
let order=(()=>{let s=[];try{s=JSON.parse(localStorage.getItem(KEY))||[]}catch{}const at=i=>{const p=s.indexOf(idOf(i));return p<0?1e3+i:p};return accts.map((_,i)=>i).sort((a,b)=>at(a)-at(b))})();
function reorder(vis){const spots=order.map((i,p)=>vis.includes(i)?p:-1).filter(p=>p>=0),o=[...order];spots.forEach((p,j)=>o[p]=vis[j]);order=o;try{localStorage.setItem(KEY,JSON.stringify(o.map(idOf)))}catch{}render()}

// 一格一根柱子，几种货币叠在一起，第一种在下面，高低按实际价值定；上面的数字仍写各自的原金额
const worth=v=>CURS.reduce((s,q)=>s+Math.max(v[q]||0,0)/PER_USD[q],0),tall=M=>Math.max(...M.map(m=>worth(m.v)),1);
// 柱子上不标数，高低一眼看得出。鼠标移上去才浮出这一根的金额
const bar=(m,label,H,mx)=>{const qs=held(m.l),t=qs.map(q=>[q,label&&label(m.v[q],q)]).filter(x=>x[1]),px=x=>`height:${(x/mx*H).toFixed(1)}px`;
  return el('span',{className:'bars',style:`height:${H}px`},t.length>0&&el('span',{className:'n v'},t.map(([q,s])=>part(s,q))),el('span',{className:'col',style:qs.length?`height:${Math.max(worth(m.v)/mx*H,2).toFixed(1)}px`:'min-height:0;height:0'},[...qs].reverse().map(q=>el('span',{className:'q'+q},order.map(a=>[a,sum(of(m.l,q).filter(t=>t.a===a))]).filter(x=>x[1]>0).map(([a,v])=>el('i',{'data-a':a,style:px(v/PER_USD[q])}))))))};
// 货币的叫法；只看一种货币时写在标题里
const CASH={USD:L('美元','US dollars'),CNY:L('人民币','yuan')};
// 每种货币那一半的顶上：左边写货币，右边是看明细的按钮，整行和下面的金额都能点
const cap=(q,t,f)=>el('div',{className:'cap',onclick:f},el('span',{},L(CASH[q],CASH[q][0].toUpperCase()+CASH[q].slice(1))),el('button',{'aria-label':L('看明细：','Details: ')+t},L('看明细','Details')));
// 背后有明细的数字都能点开，标签后面带一个箭头；算出来的平均数和差额没有明细，不带
const stat=(k,x,f)=>el(f?'button':'div',{className:'st',onclick:f},el('span',{className:'k'},k),el('b',{className:'n'},x));
// 退款单独看时按正数写、按正数画柱子，每一笔前面仍写明是退的
const refunds=(t,l)=>()=>view(t,l.filter(t=>t.v<0).map(t=>({...t,v:-t.v,back:true})));
// 总数、美元、人民币和单张卡都写同样的几项，每一年也一样。q 不写就是两种货币合计，折成美元
// 平均每月只算过完的月份，同比拿去年同一段时间来比，没有上一年就不写同比
const [MM,DD]=[+asof.slice(5,7),+asof.slice(8)],DONE=DD===new Date(asof.slice(0,4),MM,0).getDate()?MM:MM-1;
const value=(l,q)=>q?sum(of(l,q)):both(l,'USD'),only=(l,q)=>q?of(l,q):l;
const figures=(...a)=>el('div',{className:'facts'},numbers(...a).map(x=>stat(...x)));
// 每项依次是桌面上的标签、数字、点开的明细、对照表里的行名、增减方向
function numbers(all,q,name){
  const l=only(all,q),v=value(l,q),r=x=>R(x,q||'USD'),f=[],i=years.indexOf(S.y),back=l.filter(t=>t.v<0);
  const old=i>0?TX.filter(t=>t.y===years[i-1]&&mine(t)&&(S.y!==NOW||t.d.slice(5)<=asof.slice(5))):[];
  if(old.length){const d=v-value(old,q);f.push([L('同比'+(d>=0?'多':'少'),(d>=0?'Up':'Down')+' YoY'),r(Math.abs(d)),null,L('同比','YoY'),d>=0?'↑':'↓'])}
  const from=S.y||all.map(t=>t.y).sort()[0],n=(S.y&&S.y!==NOW?12:DONE)+(S.y?0:(NOW-from)*12),whole=l.filter(t=>t.y!==NOW||+t.ym.slice(5)<=DONE);
  f.push([L('平均每月','Per month'),n?r(value(whole,q)/n):'–']);
  f.push([L('笔数','Count'),l.length.toLocaleString(),l.length?()=>view(name,l):null]);
  f.push([L('退款','Refunds'),r(Math.abs(value(back,q))),back.length?refunds(name+C+L('退款','Refunds'),l):null]);
  return f;
}
function hero(l){
  if(PH())return pocket(l);
  if(held(l).length>1)return halves(l);
  const qs=held(l),said=L((S.y?S.y+'年':'全部')+(S.a==null?'支出':'，'+card(S.a)),S.a==null?(S.y?`Spent in ${S.y}`:'Total spent'):`${card(S.a)}, ${S.y||'all years'}`);
  const mk=y=>[...Array(12)].map((_,i)=>{const k=l.filter(t=>t.ym===`${y}-${String(i+1).padStart(2,'0')}`);return{y,i,l:k,v:Object.fromEntries(qs.map(q=>[q,sum(of(k,q))]))}});
  const ys=S.y?[S.y]:years,M=ys.map(mk),mx=tall(M.flat()),H=S.y?(WIDE()?96:130):WIDE()?46:80;
  const label=(v,q)=>v?R(v,q):'';
  const months=ms=>el('div',{className:'ms'},ms.map(m=>el('button',{title:order.map(a=>[a,m.l.filter(t=>t.a===a)]).filter(x=>x[1].length).map(([a,k])=>card(a)+' '+payT(k)).join('\n'),'aria-label':L(`${m.y}年${m.i+1}月`,`${MON[m.i]} ${m.y}`)+' '+payT(m.l),onclick:()=>month(`${m.y}-${String(m.i+1).padStart(2,'0')}`)},bar(m,label,H,mx),el('b',{},EN||S.y?L(`${m.i+1}月`,MON[m.i]):m.i+1))));
  return el('section',{className:'box hero o1'+(S.y?'':' multi')},el('div',{className:'sumrow'},el('div',{},el('div',{className:'mute'},said),el('div',{className:'n big'},pay(l))),l.length>0&&figures(l,qs[0],said)),
    M.map((ms,j)=>S.y?months(ms):el('div',{className:'yr'},el('button',{onclick:()=>set({y:ys[j]})},el('b',{},ys[j]),el('span',{className:'n'},pay(ms.flatMap(m=>m.l)))),months(ms))));
}
// 两种货币的合计，横在左右两套的上面。是同一个数，后面跟着换算成的人民币，不分成两栏。没有汇率就不写
const whole=(l,t,f,facts,chart)=>!DATA.no_rate&&el('div',{className:'whole'},el('div',{className:'cap',onclick:f},el('span',{},t),f&&el('button',{'aria-label':L('看明细：','Details: ')+t},L('看明细','Details'))),el('div',{className:'n big',onclick:f},el('span',{},fmt(both(l,'USD'),'USD')),el('span',{className:'as'},'≈ '+fmt(both(l,'CNY'),'CNY'))),facts,chart&&el('div',{className:'row1'},chart));
// 有两种货币时左右各一套，行列对齐。柱子各按各的最大值画，看的是自己的走势，人民币整体矮一些。点看明细或月份，打开的只有这一种货币的明细
function halves(l){
  const ys=S.y?[S.y]:years,at=(y,i)=>`${y}-${String(i+1).padStart(2,'0')}`;
  const all=held(l).map(q=>{const k=of(l,q);return{q,k,M:ys.map(y=>[...Array(12)].map((_,i)=>{const x=k.filter(t=>t.ym===at(y,i));return{y,i,l:x,v:{[q]:sum(x)}}}))}}),H=S.y?120:44;
  const every=(S.a==null?'':card(S.a)+C)+L((S.y?S.y+'年':'')+'总支出','Total spent'+(S.y?`, ${S.y}`:''));
  return el('section',{className:'box hero o1 dual split'+(S.y?' solo':'')},whole(l,every,()=>view(every,l),figures(l,null,every),yearly(l,null,b=>month(b.k))),all.map(({q,k,M},n)=>{
    const v=sum(k),mx=tall(M.flat()),r=x=>R(x,q);
    const head=(S.a==null?'':card(S.a)+C)+L((S.y?S.y+'年':'')+CASH[q]+'支出',`Spent in ${CASH[q]}`+(S.y?`, ${S.y}`:''));
    const row=(ms,last)=>el('div',{className:'ms'},ms.map(m=>el('button',{disabled:!m.l.length,'aria-label':L(`${m.y}年${m.i+1}月`,`${MON[m.i]} ${m.y}`)+' '+fmt(m.v[q],q),onclick:()=>month(at(m.y,m.i),false,q)},bar(m,x=>x?r(x):'',H,mx),last&&el('b',{},EN?MON[m.i]:[m.i+1,el('span',{className:'u'},'月')]))));
    return el('div',{className:'half'},cap(q,head,()=>view(head,k)),el('div',{className:'n big',onclick:()=>view(head,k)},part(fmt(v,q),q)),figures(l,q,head),
      M.map((ms,j)=>{const y=ms.flatMap(m=>m.l);return S.y?row(ms,true):el('div',{className:'yr'+(y.length?'':' none')},el('button',{onclick:()=>set({y:ys[j]})},el('b',{},ys[j]),el('span',{className:'n'},y.length?part(fmt(sum(y),q),q):L('没有账单','No bills'))),row(ms,j===M.length-1))}))}));
}
function wallet(){
  const l=TX.filter(t=>!S.y||t.y===S.y),vis=order.filter(i=>i===S.a||l.some(t=>t.a===i)),box=el('div',{className:'stack'+(S.a==null?'':' any')});
  const STEP=PH()?54:62;let skip=false;
  const move=(from,to)=>{const o=[...vis];o.splice(to,0,o.splice(from,1)[0]);reorder(o)};
  vis.forEach((i,p)=>{const q=accts[i].cur,k=l.filter(t=>t.a===i),v=sum(of(k,q)),us=k.filter(t=>t.o!=null),tot=sum(of(l,q));
    const grip=el('span',{className:'grip','aria-hidden':'true'},sv('svg',{viewBox:'0 0 16 16'},...[3,8,13].flatMap(y=>[5,11].map(x=>sv('circle',{cx:x,cy:y,r:1.5})))));
    const b=el('button',{className:'bank','aria-pressed':S.a===i,'aria-label':`${card(i)} ${fmt(v,q)}`+L('，点按只看这张卡，拖动或按 Alt 加上下键调整顺序','. Click to see only this card. Drag, or press Alt with the up and down keys, to reorder'),'data-a':i,style:`--c:${TONE[i]}`},el('span',{className:'t'},grip,el('span',{className:'nm'},accts[i].name,accts[i].no&&el('small',{},accts[i].no)),el('span',{className:'am'},N(fmt(v,q)),tot>0&&el('small',{},us.length>0&&L(`另有 ${R(sum(us),'USD')}，`,`plus ${R(sum(us),'USD')}, `),`${(v/tot*100).toFixed(v/tot<.01?1:0)}%`))),el('span',{className:'foot'},N(accts[i].no?'•••• '+accts[i].no:'','pan')));
    b.onclick=()=>{if(skip){skip=false;return}set({a:S.a===i?null:i})};
    b.onkeydown=e=>{const d=e.altKey&&{ArrowUp:-1,ArrowDown:1}[e.key];if(d&&vis[p+d]!=null){e.preventDefault();move(p,p+d);document.querySelector(`[data-a="${i}"]`).focus()}};
    // 鼠标整张卡都能拖，触屏只从左侧小点拖，避免妨碍页面滚动
    b.onpointerdown=e=>{if(e.button||(e.pointerType!=='mouse'&&!e.target.closest('.grip')))return;skip=false;const y0=e.clientY+scrollY;let on=false,to=p;const all=[...box.children];
      const mv=e=>{const dy=e.clientY+scrollY-y0;if(!on){if(Math.abs(dy)<6)return;on=true;b.setPointerCapture(e.pointerId);b.classList.add('drag')}
        to=Math.max(0,Math.min(vis.length-1,p+Math.round(dy/STEP)));b.style.transform=`translateY(${dy}px)`;all.forEach((n,j)=>{if(n!==b)n.style.transform=j>p&&j<=to?`translateY(${-STEP}px)`:j<p&&j>=to?`translateY(${STEP}px)`:''})};
      const end=e=>{b.removeEventListener('pointermove',mv);b.removeEventListener('pointerup',end);b.removeEventListener('pointercancel',end);document.removeEventListener('pointermove',mv);if(!on)return;skip=true;setTimeout(()=>skip=false);b.classList.remove('drag');all.forEach(n=>n.style.transform='');if(e.type==='pointerup'&&to!==p)move(p,to)};
      b.addEventListener('pointermove',mv);b.addEventListener('pointerup',end);b.addEventListener('pointercancel',end)};
    const peek=on=>{document.querySelector('.hero')?.classList.toggle('peek',on);document.querySelectorAll('.ms i').forEach(n=>n.classList.toggle('lit',on&&+n.dataset.a===i))};b.onpointerenter=e=>{if(e.pointerType==='mouse'&&S.a==null)peek(true)};b.onpointerleave=()=>peek(false);b.ondragstart=()=>false;box.append(b)});
  return el('section',{className:'o2'},box,S.a!=null&&el('p',{style:'margin-top:14px;text-align:center'},el('button',{className:'all',onclick:()=>set({a:null})},L('看全部银行卡','Show all cards'))));
}
// 首屏只放八个大类，次序固定，不随金额变：先是吃、穿用、住、行，再是服务、规费和资金往来。换到哪一年，同一类都在同一个位置
// 每项依次是名称、图标、色相、包含的类别或子类；子类单独写出来的，不跟着它的上级类别走
const GROUPS=[['超市与餐饮','超市与食品',132,'超市与食品','餐饮'],['购物','网购与购物',352,'网购与购物'],['家居与数码','家居与数码',172,'家装与工具','数码电器'],['交通与旅行','购车、车贷与维修',255,'购车、车贷与维修','租车','旅行与出行','油费与路途补给','保险'],
  ['软件与通讯','软件与订阅',285,'软件与订阅','通讯与网络'],['医疗与生活服务','医疗与视力',212,'医疗与视力','寄递','休闲'],['税费与法律','税费与政府收费',48,'税费与政府收费','法律服务','银行手续费与利息'],['转账与取现','私人转账',92,'私人转账','汇款','ATM 取现']];
const has=(g,c)=>g.indexOf(c,3)>0,grp=c=>GROUPS.find(g=>has(g,c))||GROUPS.find(g=>has(g,DATA.subs[c]))||[nm(c),c,hue(c)];
const place=k=>{const i=GROUPS.findIndex(g=>nm(g[0])===k);return i<0?GROUPS.length:i};
const packs=l=>{const m=new Map;for(const x of by(l,'c')){const g=grp(x.k);if(!m.has(g[0]))m.set(g[0],{k:nm(g[0]),c:g[1],h:g[2],l:[],v:0,subs:[]});const o=m.get(g[0]);o.l.push(...x.l);o.v+=x.v;o.subs.push(x)}return [...m.values()].sort((a,b)=>place(a.k)-place(b.k)||b.v-a.v)};
const unit=l=>l.every(t=>t.c==='私人转账')?'人':'家';
// 同一类别拆出的几个子类色相依次错开，次序固定，不随金额变
const tint=c=>{const p=DATA.subs[c];return p?hue(c)+26*Object.keys(DATA.subs).filter(k=>DATA.subs[k]===p).indexOf(c):hue(c)};
const share=(l,tot,q)=>(sum(of(l,q))/Math.max(sum(of(tot,q)),1)*100).toFixed(0).replace(/^-0$/,'0')+'%';
function tile(k,c,h,l,tot,rows,u){if(PH())return el('button',{className:'cat',style:`--h:${h}`,onclick:()=>view(k,l)},el('span',{className:'ti'},ico(c),el('span',{},k)),el('small',{className:'cut'},rows.slice(0,3).map(s=>nm(s.k)).join(L('、',', '))),N(pay(l,R)));
  const f=()=>view(k,l),n=rows.length>4?3:4;
  return el('div',{className:'cat',style:`--h:${h}`},el('button',{className:'top',onclick:f},el('span',{className:'ti'},ico(c),el('span',{},k),held(tot).length<2&&el('em',{className:'n'},share(l,tot,held(l)[0]))),N(pay(l,R))),el('div',{className:'ls'},rows.slice(0,n).map(s=>li(nm(s.k),pay(s.l,R),()=>view(nm(s.k),s.l))),rows.length>4&&li(L(`其他 ${rows.length-3} ${u}`,`${rows.length-3} more`),pay(rows.slice(3).flatMap(s=>s.l),R),f)));
}
function cats(l){
  const g=packs(l),tot=l;if(!g.length)return el('section',{className:'box o3'},L('没有支出。','No spending.'));
  // 某一类这一年或这张卡没有支出时照样留着位置
  const all=[...GROUPS.map(([k,c,h])=>g.find(x=>x.k===nm(k))||{k:nm(k),c,h,l:[],subs:[]}),...g.filter(x=>place(x.k)===GROUPS.length)];
  return el('section',{className:'cats o3'+(all.length%4?'':WIDE()?' four':' duo')},all.map(x=>groupTile(x,tot)));
}
// 子类只有一两个时，直接列商家更有用
const groupTile=(x,tot)=>x.l.length?tile(x.k,x.c,x.h,x.l,tot,...(x.subs.length>2?[x.subs,'类']:[by(x.l,'b'),unit(x.l)])):el('div',{className:'cat idle',style:`--h:${x.h}`},el('div',{className:'ti'},ico(x.c),el('span',{},x.k)),el('p',{},L('没有支出','No spending')));
function slip(l,n=PH()?5:40,when=full){const g=l.filter(t=>t.v>0).sort((a,b)=>wt(b)-wt(a));return g.length?el('section',{className:'box slip o7'},head(L('最大的几笔','Largest transactions'),null,()=>sheet(L('从大到小','Largest first'),[summary(g),panel(L('每一笔','All transactions'),40,g.map(t=>({k:t.b,s:full(t.d)+C+card(t.a),l:[t],f:()=>view(t.b,l.filter(x=>x.b===t.b))})))])),g.slice(0,n).map(t=>el('button',{className:'li',onclick:()=>view(t.b,l.filter(x=>x.b===t.b))},el('span',{className:'cut'},t.b,el('small',{},when(t.d)+C+card(t.a))),N(fmt(t.v,t.q))))):null}
function eat(l){
  const e=l.filter(t=>['超市与食品','餐饮'].includes(t.g)),buy=e.filter(t=>t.v>0),shop=buy.filter(t=>t.g==='超市与食品').length;if(!buy.length)return null;
  const g=by(buy,'b').sort((a,b)=>b.l.length-a.l.length||b.v-a.v).slice(0,10),mx=g[0].l.length;
  return el('section',{className:'box eat o6'},head(L('吃饭','Food'),pay(e,R),()=>view(L('吃饭','Food'),e)),el('p',{},L(`买菜 ${shop} 次，在外面吃 ${buy.length-shop} 次`,`${shop} grocery trips, ${buy.length-shop} meals out`)),el('div',{className:'plates'},g.map(x=>el('button',{className:'plate','data-w':1.4+Math.sqrt(x.l.length/mx),'aria-label':`${x.k} ${L(x.l.length+' 次',cnt(x.l.length))} ${payT(x.l)}`,onclick:()=>view(x.k,x.l)},N(x.l.length),el('span',{},x.k),el('small',{className:'n'},payT(x.l,R))))));
}
function travel(l){
  // 一张票的起点、途经和终点各算一次，合计时仍只算一笔
  const g=by(l.filter(t=>t.v>0).flatMap(t=>t.p.map(at=>({t,at,v:t.v,q:t.q}))),'at').map(x=>({...x,l:x.l.map(o=>o.t),c:cities[x.k]})).sort((a,b)=>b.l.length-a.l.length);if(!g.length)return null;
  const cn=x=>x.c.n+C+x.c.s,cs=L(`${g.length} 座城市`,g.length===1?'1 city':`${g.length} cities`);
  const st=new Set(g.map(x=>x.c.s)),land=new Set(g.map(x=>x.c.c)),mx=g[0].l.length,s=sv('svg',{id:'map',role:'group','aria-label':L('去过的城市，可缩放','Cities you have been to. Zoomable')},sv('path',{class:'land',d:DATA.map.land}),sv('path',{class:'line',d:DATA.map.borders}));
  const olds=[];if(S.y)for(const p of new Set(TX.filter(t=>t.v>0&&t.y!==S.y).flatMap(t=>t.p))){const n=sv('circle',{class:'old',cx:cities[p].x,cy:cities[p].y});olds.push(n);s.append(n)}
  const rad=x=>(6+22*Math.sqrt(x.l.length/mx))*Math.min(1,.4+.1*V.k),dots=[],V={k:1,x:500,y:285},MAX=360,TALL=PH()?880:640;let moved=false;
  for(const x of g){const n=sv('circle',{cx:x.c.x,cy:x.c.y});dots.push(n);s.append(n)}
  const names=sv('g');s.append(names);
  // 写名字先写大城市，和普通地图一样；圆点大小才看笔数。放到只剩一座城那么近时，圆点大的先写
  const big=[...g].sort((a,b)=>a.c.m-b.c.m||b.l.length-a.l.length),major=big.filter(x=>x.c.m===1);
  // 移到刚好装下这几座城市
  const span=(xs,w,h,lo,hi)=>{const X=xs.map(x=>x.c.x),Y=xs.map(x=>x.c.y),a=Math.min(...X),b=Math.max(...X),c=Math.min(...Y),d=Math.max(...Y);return[(a+b)/2,(c+d)/2,Math.max(lo,Math.min(hi,w/Math.max(b-a,.01),h/Math.max(d-c,.01)))]},fit=(...a)=>fly(...span(...a));
  const btn=(t,a,f)=>el('button',{'aria-label':a,onclick:f},t),plus=btn('+',L('放大','Zoom in'),()=>V.k===1?fly(g[0].c.x,g[0].c.y,6):fly(V.x,V.y,V.k*1.8)),minus=btn('−',L('缩小','Zoom out'),()=>fly(V.x,V.y,V.k/1.8)),home=btn(L('全图','Reset'),L('回到全图','Show the whole map'),()=>fly(500,285,1));
  // 圆点和字保持屏幕大小不变，放大后挤在一起的城市会分开，名字也随之多显示
  function draw(){const u=1/V.k,w=960*u,h=TALL*u;V.x=Math.max(20+w/2,Math.min(980-w/2,V.x));V.y=h>640?285:Math.max(-35+h/2,Math.min(605-h/2,V.y));const X=V.x-w/2,Y=V.y-h/2;
    s.setAttribute('viewBox',`${X} ${Y} ${w} ${h}`);s.classList.toggle('in',V.k>1);olds.forEach(n=>n.setAttribute('r',4*u*Math.min(1,.5+.1*V.k)));dots.forEach((n,i)=>n.setAttribute('r',rad(g[i])*u));
    const fs=PH()?36:25,put=[],kids=[];for(const x of V.k<3&&major.length?major:V.k<60?big:g){const cx=(x.c.x-X)/u,cy=(x.c.y-Y)/u;if(cx<0||cx>960||cy<0||cy>TALL)continue;const r=rad(x)+8,tw=[...x.c.n].reduce((a,c)=>a+(c>'\u2e7f'?1:.56),0)*fs;
      // 右边写不下就写左边
      const b=[cx+r,cx-r-tw].map(x0=>[x0,cy-fs*.7,x0+tw,cy+fs*.7]).find(b=>b[0]>0&&b[2]<955&&!put.some(q=>b[0]<q[2]+14&&b[2]+14>q[0]&&b[1]<q[3]&&b[3]>q[1]));if(!b)continue;put.push(b);
      kids.push(sv('text',{'data-i':g.indexOf(x),x:X+b[0]*u,y:x.c.y+fs*.33*u,'font-size':fs*u,'stroke-width':6*u},x.c.n))}
    names.replaceChildren(...kids);plus.disabled=V.k>=MAX;minus.disabled=home.disabled=V.k===1}
  // 平滑移到某处并放大；途中再点或滚动，以后一次为准
  let trip=0;
  function fly(x,y,k){k=Math.max(1,Math.min(MAX,k));if(k<1.02)k=1;say();const me=++trip,a={...V},t0=performance.now(),ms=matchMedia('(prefers-reduced-motion:reduce)').matches?0:420;
    const step=t=>{if(me!==trip)return;const p=ms?Math.min(1,Math.max(0,t-t0)/ms):1,e=1-(1-p)**3,z=a.k*(k/a.k)**e,w=k===a.k?e:(1/a.k-1/z)/(1/a.k-1/k);V.k=p<1?z:k;V.x=a.x+(x-a.x)*w;V.y=a.y+(y-a.y)*w;draw();if(p<1)requestAnimationFrame(step)};step(t0)}
  const at=(x,y)=>new DOMPoint(x,y).matrixTransform(s.getScreenCTM().inverse());
  // 指针下面的城市，近的在前，指着名字就是那一座。小圆点按得到，留一圈余量
  const under=e=>{const w=e.target.dataset?.i;if(w!=null)return[{x:g[w],i:+w}];const p=at(e.clientX,e.clientY),room=e.pointerType==='touch'?22:8;const h=g.map((x,i)=>({x,i,d:Math.hypot(x.c.x-p.x,x.c.y-p.y)*V.k-rad(x)})).filter(o=>o.d<=room).sort((a,b)=>a.d-b.d);return h[0]?.d<0?h.filter(o=>o.d<0):h};
  const crowd=h=>h.length>1&&V.k<MAX&&h.some(o=>Math.hypot(o.x.c.x-h[0].x.c.x,o.x.c.y-h[0].x.c.y)>.02);
  const tip=el('div',{className:'tip',hidden:true});
  // 说明写在圆点上方，靠边时往里收
  function say(h){dots.forEach((n,i)=>n.classList.toggle('hot',!!h&&h.some(o=>o.i===i)));tip.hidden=!h;if(!h)return;const x=h[0].x,many=crowd(h);
    tip.replaceChildren(el('b',{},many?L(`这里有 ${h.length} 座城市`,`${h.length} cities here`):cn(x)),el('span',{},many?L('点一下放大','Click to zoom in'):cnt(x.l.length)+C+payT(x.l,R)));
    const b=dots[h[0].i].getBoundingClientRect(),m=s.getBoundingClientRect(),c=b.left+b.width/2-m.left,w=tip.offsetWidth;if(c<0||c>m.width||b.bottom<m.top||b.top>m.bottom)return void(tip.hidden=true);
    const up=b.top-m.top-tip.offsetHeight-8;tip.style.left=Math.max(4,Math.min(m.width-w-4,c-w/2))+'px';tip.style.top=(up<4?b.bottom-m.top+8:up)+'px'}
  // 点城市看明细；几座挤在一起先放大，一次最多八倍，免得认不出是哪一带；点空白处放大那一带
  s.onclick=e=>{if(moved)return;const h=under(e);if(!h.length){const p=at(e.clientX,e.clientY);return fly(p.x,p.y,V.k*2.5)}
    if(!crowd(h)){say();return view(cn(h[0].x),h[0].x.l)}
    fit(h.map(o=>o.x),480,320,V.k*2.5,V.k*8)};
  s.addEventListener('pointermove',e=>{if(e.pointerType==='touch'||e.buttons)return;const h=under(e);s.style.cursor=h.length?'pointer':V.k===1?'zoom-in':'';say(h.length?h:null)});s.addEventListener('pointerleave',()=>say());
  function zoom(f,p=V){trip++;say();const k=Math.max(1,Math.min(MAX,V.k*f)),r=V.k/k;V.x=p.x+(V.x-p.x)*r;V.y=p.y+(V.y-p.y)*r;V.k=k<1.02?1:k;draw()}
  // 正在滚动页面时经过地图不缩放；已经是全图时向下滚照常滚动页面
  s.addEventListener('wheel',e=>{if(performance.now()-lastScroll<350||(e.deltaY>0&&V.k===1)||(e.deltaY<0&&V.k>=MAX))return;e.preventDefault();zoom(Math.exp(-Math.max(-120,Math.min(120,e.deltaY))*.0025),at(e.clientX,e.clientY))},{passive:false});
  const pt=new Map;s.onpointerdown=e=>{if(e.button)return;if(!pt.size)moved=false;pt.set(e.pointerId,[e.clientX,e.clientY])};
  s.onpointermove=e=>{const o=pt.get(e.pointerId);if(!o)return;const q=[e.clientX,e.clientY];
    if(pt.size===2){const z=[...pt].find(([id])=>id!==e.pointerId)[1],d=a=>Math.hypot(a[0]-z[0],a[1]-z[1]);moved=true;zoom(d(q)/Math.max(d(o),1),at((q[0]+z[0])/2,(q[1]+z[1])/2))}
    else if(V.k>1){if(!moved&&Math.hypot(q[0]-o[0],q[1]-o[1])<5)return;if(!moved){moved=true;trip++;say();s.setPointerCapture(e.pointerId)}const a=at(...o),b=at(...q);V.x+=a.x-b.x;V.y+=a.y-b.y;draw()}
    pt.set(e.pointerId,q)};
  s.onpointerup=s.onpointercancel=e=>pt.delete(e.pointerId);s.onpointerleave=e=>{if(!s.hasPointerCapture(e.pointerId))pt.delete(e.pointerId)};
  // 手机屏幕窄，一打开就对准去过的地方，隔着大洋时才是全图
  if(PH()){[V.x,V.y,V.k]=span(g,520,430,1,7);if(V.k<1.4)V.k=1}
  draw();
  return el('section',{className:'box go grow o5'},el('div',{className:'head'},ttl(cs+(land.size>1?L(`，${land.size} 个国家和地区`,`, ${land.size} countries and regions`):st.size>1?L(`，${st.size} 个州`,`, ${st.size} states`):L(`，都在${[...st][0]}`,`, ${[...st][0]}`)),()=>sheet(L('去过的城市','Cities'),[summary([...new Set(g.flatMap(x=>x.l))]),panel(cs,230,[...g].sort((a,b)=>b.v-a.v).map(x=>({k:x.c.n,s:x.c.s+C+cnt(x.l.length),l:x.l,f:()=>view(cn(x),x.l)})))])),S.y&&el('span',{className:'mute'},L('棕色点是其他年份','Brown dots are other years'))),el('div',{className:'mapw'},s,tip,el('div',{className:'zoom'},plus,minus,home)),PH()?el('div',{},g.map(x=>el('button',{className:'li',onclick:()=>view(cn(x),x.l)},el('span',{className:'cut'},x.c.n,el('small',{},x.c.s)),N(cnt(x.l.length))))):el('div',{},g.slice(0,9).map((x,i)=>{const n=li(x.c.n,cnt(x.l.length),()=>view(cn(x),x.l));n.onpointerenter=e=>{if(e.pointerType!=='touch')say([{x,i}])};n.onpointerleave=()=>say();return n})));
}
// 按月付的在前，按年付的在后，各自从贵到便宜。在订的只看现在，不随年份变；选了一张卡，就只列最近一次从这张卡扣的
const plans=()=>DATA.plans.map(p=>{const l=p.tx.map(i=>TX[i]),y=p.every==='year';return{...p,k:nm(p.name),l,y,m:p.price/(y?12:1),next:due(p.start,y?12:1),on:l.filter(t=>t.v>0&&t.d===p.last).at(-1)}}).filter(p=>mine(p.on)).sort((a,b)=>a.y-b.y||b.m/PER_USD[b.cur]-a.m/PER_USD[a.cur]);
// 从上次扣款往后推到今天或以后，月底的日子在短的月份里取最后一天
function due(last,step){const t=new Date,now=`${t.getFullYear()}-${String(t.getMonth()+1).padStart(2,'0')}-${String(t.getDate()).padStart(2,'0')}`;for(let n=step;;n+=step){const k=ymAdd(last.slice(0,7),n),d=`${k}-${String(Math.min(+last.slice(8),new Date(+k.slice(0,4),+k.slice(5),0).getDate())).padStart(2,'0')}`;if(d>=now)return d}}
const each=(ps,n)=>CURS.filter(q=>ps.some(p=>p.cur===q)).map(q=>part(fmt(ps.filter(p=>p.cur===q).reduce((s,p)=>s+p.m*n,0),q),q)),per=y=>el('small',{},y?L('/年','/yr'):L('/月','/mo'));
const plan=(p,i,sub)=>el('button',{className:'app'+(p.live?'':' off'),style:`--h:${(248+i*47)%360}`,onclick:()=>view(p.k,p.l)},el('i',{'aria-hidden':'true'},p.k[0].toUpperCase()),el('span',{className:'w'},el('b',{className:'cut'},p.k),el('small',{className:'cut'},sub)),p.live?el('span',{className:'n'},fmt(p.price,p.cur),per(p.y)):N(pay(p.l)));
const soon=p=>L('下次 ','Next ')+(+p.next.slice(0,4)>new Date().getFullYear()?long:day)(p.next);
function soft(){const ps=plans(),on=ps.filter(p=>p.live),terms=[on.filter(p=>!p.y),on.filter(p=>p.y)].filter(g=>g.length);return on.length?el('section',{className:'box soft o4'},el('div',{className:'head'},ttl(L('长期订阅','Subscriptions'),()=>planSheet(ps)),el('span',{className:'n sums'},terms.map(g=>el('span',{},each(g,g[0].y?12:1),per(g[0].y))))),terms.map(g=>el('div',{className:'term'},g.map(p=>plan(p,on.indexOf(p),soon(p)))))):null}
function planSheet(ps){const on=ps.filter(p=>p.live),off=ps.filter(p=>!p.live).sort((a,b)=>b.last.localeCompare(a.last)),from=p=>p.l.map(t=>t.ym).sort()[0];
  const group=(t,l,sub,c='')=>l.length>0&&el('section',{className:'pan2 subs '+c},el('h2',{},t),el('div',{className:'grid'},l.map(p=>plan(p,on.indexOf(p),sub(p)))));
  sheet(L('长期订阅','Subscriptions'),[el('section',{className:'box hero'},el('div',{className:'sumrow'},el('div',{},el('div',{className:'mute'},L('平均每月','Per month')),el('div',{className:'n big'},each(on,1))),el('div',{className:'facts'},stat(L('一年合计','Per year'),each(on,12)),stat(L('在订','Active'),on.length)))),
    group(L('按月付','Monthly'),on.filter(p=>!p.y),soon),group(L('按年付','Yearly'),on.filter(p=>p.y),soon),
    group(L('已停','Stopped'),off,p=>from(p)===p.last.slice(0,7)?ymText(from(p)):L(`${ymText(from(p))}到${ymText(p.last.slice(0,7))}`,`${ymText(from(p))} to ${ymText(p.last.slice(0,7))}`),'gone')])}

const row=t=>el(PH()?'button':'div',{className:'tx',style:`--h:${hue(t.c)}`,onclick:PH()?()=>view(t.b,pick().filter(x=>x.b===t.b)):null},el('span',{className:'ic'},ico(t.c)),el('span',{className:'w'},el('b',{className:'cut',title:t.raw},t.b),el('small',{className:'cut'},el('span',{className:'dot',style:`background:${TONE[t.a]}`}),day(t.d)+C+card(t.a)+(t.p.length>1?C+t.p.map(p=>cities[p].n).join(L(' 到 ',' to ')):'')+(t.o==null?'':C+L('原付 ','paid ')+fmt(t.o,'CNY')))),N((t.back||t.v<0?L('退 ','Refund '):'')+fmt(Math.abs(t.v),t.q),t.back||t.v<0?'ref':''));
// 手机上一个月一段，月份和合计滑动时停在顶上。滑到哪里才画到哪里
const block=(t,l,c,h)=>el('section',{className:'mon',style:h==null?null:`--h:${h}`},el('div',{className:'side'},c&&ico(c),el('b',{},t),N(pay(l))),el('div',{className:'txs'},l.map(row)));
function lazy(box,make,root=null){let i=0;const end=el('div',{className:'end'}),add=()=>{let n=0;while(i<make.length&&n<40){const x=make[i++]();n+=x.querySelectorAll('.tx').length;end.before(x)}ob.unobserve(end);if(i<make.length)ob.observe(end);else end.remove()},ob=new IntersectionObserver(e=>{if(e.some(x=>x.isIntersecting))add()},{root,rootMargin:'900px 0px'});box.append(end);add()}
const latest=(a,b)=>b.d.localeCompare(a.d)||b.v-a.v;
function drawList(){if(!$('list'))return;
  const q=S.q.trim().toLowerCase(),l=pick().filter(t=>!q||(t.b+' '+t.raw+' '+nm(t.c)+' '+nm(t.g)+' '+nm(grp(t.c)[0])+' '+card(t.a)).toLowerCase().includes(q)).sort(latest),g=by(l,'ym').sort((a,b)=>b.k.localeCompare(a.k)),n=q?g.length:S.n;
  $('cnt').textContent=q?L(`找到 ${l.length} 笔`,`${l.length} found`)+(l.length?C+payT(l):''):'';
  if(PH()){$('list').replaceChildren();return lazy($('list'),g.map(m=>()=>block(ymText(m.k),m.l)))}
  $('list').replaceChildren(...g.slice(0,n).map(m=>el('div',{className:'mon'},el('div',{className:'side'},el('b',{},ymText(m.k)),N(pay(m.l))),el('div',{className:'txs'},m.l.map(row)))),...(g.length>n?[el('button',{className:'more',onclick:()=>{S.n+=3;drawList()}},L(`再看更早的，还有 ${g.length-n} 个月`,`Show earlier, ${g.length-n} more month${g.length-n===1?'':'s'}`))]:[]));
}
// 悬空卡片里再点进下一层时记住上一层和滚动位置，可以返回；翻到相邻月份不算新的一层
const hist=[],arrow=p=>sv('svg',{class:'i',viewBox:'0 0 24 24','aria-hidden':'true'},sv('path',{d:p}));
// 手机上每进一层记一条浏览记录，返回键和返回手势就退回上一层，不会离开网页
let deep=0;if(history.state?.n)history.replaceState(null,'');
const back=()=>{const [k,y]=hist.pop();$('sh').replaceChildren(...k);$('dlg').scrollTop=y};
addEventListener('popstate',e=>{const n=e.state?.n||0;if(n>deep)return history.back();while(deep>n){deep--;hist.length?back():$('dlg').close()}});
$('dlg').addEventListener('close',()=>{if(deep){const n=deep;deep=0;history.go(-n)}});
function sheet(title,kids,nav,swap){const d=$('dlg'),s=$('sh'),was=d.open;if(!d.open)hist.length=0;else if(!swap)hist.push([[...s.childNodes],d.scrollTop]);
  if(PH()&&!(was&&swap))history.pushState({n:++deep},'');
  const rd=(t,a,f,c='')=>el('button',{className:'rd '+c,'aria-label':a,title:a,disabled:!f,onclick:f},t);
  if(PH()){s.replaceChildren(el('div',{className:'mb'},rd(arrow('M15 5l-7 7 7 7'),L('返回','Back'),()=>deep?history.back():d.close()),el('h2',{},title),nav&&rd(arrow('M14 6l-6 6 6 6'),L('上个月','Previous month'),nav[0],'g'),nav&&rd(arrow('M10 6l6 6-6 6'),L('下个月','Next month'),nav[1],'g'),hist.length>0&&rd(arrow('M6 6l12 12M18 6L6 18'),L('关闭','Close'),()=>d.close())),...kids.filter(Boolean));
    if(was&&!swap&&!matchMedia('(prefers-reduced-motion:reduce)').matches)s.animate([{transform:'translateX(36px)',opacity:0},{transform:'none',opacity:1}],{duration:200,easing:'cubic-bezier(.2,.8,.2,1)'})}
  else s.replaceChildren(el('div',{className:'mb'},hist.length>0&&rd('↩',L('返回上一层','Back'),back),nav&&rd('‹',L('上个月','Previous month'),nav[0]),el('h2',{},title),nav&&rd('›',L('下个月','Next month'),nav[1]),rd('×',L('关闭','Close'),()=>d.close(),'x')),...kids.filter(Boolean));
  if(!d.open){const h=document.documentElement;h.style.setProperty('--sb',innerWidth-h.clientWidth+'px');d.showModal()}snug(s);d.scrollTop=0}
const ymText=k=>L(`${k.slice(0,4)}年${+k.slice(5)}月`,`${MON[k.slice(5)-1]} ${k.slice(0,4)}`),ymAdd=(k,n)=>{const i=k.slice(0,4)*12+ +k.slice(5)-1+n;return `${Math.floor(i/12)}-${String(i%12+1).padStart(2,'0')}`};
// 总额一块：同一个月按天画柱，跨月按月画柱，柱子都能点
// 月份写几个、数字标几个由宽度决定，窗口变宽变窄时重画
function summary(...a){const n=totals(...a);n.again=()=>summary(...a);return n}
function totals(l,title,facts,name=title||L('支出','Spending')){
  if(PH())return pocketTotals(l,title,facts,name);
  const qs=held(l);if(qs.length<2)return el('section',{className:'box hero'},totalsOf(l,title,facts));
  // 两种货币左右各一套，点看明细只看那一种
  return el('section',{className:'box hero dual split solo'},whole(l,L('合计','Total'),null,el('div',{className:'facts'},brief(l,null,title,facts)),run(l,null,title)),qs.map((q,n)=>{const k=of(l,q),t=name+C+CASH[q];return el('div',{className:'half'},cap(q,t,()=>view(t,k)),totalsOf(k,t,facts,()=>view(t,k)))}));
}
// 明细里的几项，三处写法相同。退款是少数，只在总览写一处
const brief=(...a)=>briefs(...a).map(x=>stat(...x)),briefs=(l,q,title,facts)=>[...(facts?facts(q):[]),[L('笔数','Count'),l.length.toLocaleString()]];
// 同一个月按天，跨月按月，一天或一个月一根柱子
function spans(l){
  const qs=held(l),ks=[...new Set(l.map(t=>t.ym))].sort(),one=ks.length<2;
  let cols=[];if(one){const k=ks[0],n=new Date(+k.slice(0,4),+k.slice(5),0).getDate();if(new Set(l.map(t=>t.d)).size>1)cols=[...Array(n)].map((_,i)=>({t:i+1,k:`${k}-${String(i+1).padStart(2,'0')}`,n:day(`${k}-${String(i+1).padStart(2,'0')}`)}))}
  else for(let k=ks[0];k<=ks.at(-1);k=ymAdd(k,1))cols.push({t:k.slice(5)==='01'||k===ks[0]?L(`${k.slice(2,4)}年${+k.slice(5)}月`,`${MON[k.slice(5)-1]} ’${k.slice(2,4)}`):L(+k.slice(5)+'月',MON[k.slice(5)-1]),k,n:ymText(k)});
  for(const b of cols){b.l=l.filter(t=>(one?t.d:t.ym)===b.k);b.v=Object.fromEntries(qs.map(q=>[q,sum(of(b.l,q))]))}
  return{one,cols};
}
// 月份写得下几个就写几个，按 1、2、3、6、12 个月取间隔，从一月对齐
function marks(one,wide){
  const step=one?(wide>=26?1:wide*5>=26?5:10):[1,2,3,6,12].find(s=>s*wide>=(EN?52:60))||24;
  return(b,i)=>one?i===0||(i+1)%step===0||step===1:step===24?b.k.slice(5)==='01'&&b.k.slice(0,4)%2===0:(b.k.slice(5)-1)%step===0;
}
const sheetW=()=>Math.min(1440,innerWidth-72);
function totalsOf(l,title,facts,half){
  const qs=[l[0].q],{one,cols}=spans(l);
  const wide=(sheetW()-110)/(half&&innerWidth>=760?2.1:1)/Math.max(cols.length,1);
  const many=cols.length>12,H=100,at=marks(one,wide),mx=tall(cols);
  return [el('div',{className:'sumrow'},el('div',{className:'n big',onclick:half||null},pay(l)),el('div',{className:'facts'},brief(l,qs[0],title,facts))),
    cols.length>1&&el('div',{className:'ms'+(many?' many':'')},cols.map((b,i)=>el('button',{title:`${b.n} ${payT(b.l)}`,'aria-label':`${b.n} ${payT(b.l)}`,disabled:!b.l.length,onclick:()=>view(title?title+C+b.n:b.n,b.l)},bar(b,(v,q)=>v?R(v,q):'',H,mx),el('b',{},at(b,i)?b.t:'\u00a0'))))];
}
function panel(title,h,rows){rows.forEach(r=>r.v=heft(r.l));const mx=Math.max(...rows.map(r=>r.v),1e-9);return el('section',{className:'pan2',style:`--h:${h};margin-top:14px`},el('h2',{},title),el('div',{className:'cols',style:`--s:${rows.some(r=>r.s.length>14)?250:rows.some(r=>r.s.length>6)?170:110}px`},rows.map(r=>el('button',{className:'pr',onclick:r.f},el('span',{className:'cut'},r.k),el('small',{},r.s),N(r.v<0&&held(r.l).length<2?L('退 ','Refund ')+fmt(-sum(r.l),r.l[0].q):pay(r.l)),el('i',{style:`width:${Math.max(r.v/mx*100,.8).toFixed(1)}%`})))))}
// 按内容决定分到哪一层：几个大类就分大类，一个大类就分子类，一个子类就分商家
function view(title,l,{facts,nav,swap,base}={}){
  const g=packs(l),subs=by(l,'c'),shops=by(l,'b'),tot=l,u=unit(l),single=new Set(l.map(t=>t.ym)).size<2;
  const tiles=g.length>1?g.map(x=>groupTile(x,tot)):subs.length>1?subs.map(x=>tile(nm(x.k),x.k,tint(x.k),x.l,tot,by(x.l,'b'),unit(x.l))):null;
  let mid=null;if(tiles){const cards=tiles.length,wide=l.length>5,cols=cards===4&&wide?2:cards===7?4:3,r=Math.ceil(cards/cols);mid=el('div',{className:'two'+(wide?'':' one')},el('section',{className:'cats'+(cols===2?' duo':cards===7||(cards===4&&innerWidth>1080)?' four':'')},tiles),wide&&slip(l,r<2?3:r<3?6:9,single?day:d=>L(d.slice(2,4)+'年'+day(d),long(d))))}
  else if(shops.length>1)mid=panel(L(`${shops.length} ${u==='人'?'个收款人':'个商家'}`,`${shops.length} ${u==='人'?'payees':'merchants'}`),tint(subs[0].k),shops.map(x=>({k:x.k,s:cnt(x.l.length,u==='人'?'payment':'purchase'),l:x.l,f:()=>view(x.k,x.l)})));
  const part=single&&g.length>1?g.map(x=>[x.k,x.c,x.h,x.l]):single&&subs.length>1?subs.map(x=>[nm(x.k),x.k,tint(x.k),x.l]):null;
  // 手机滑到哪里画到哪里；只有一家时，每一笔不必再点开自己
  if(PH()){const box=el('div',{className:'all-tx'+(shops.length<2?' flat':'')});lazy(box,part?part.map(([k,c,h,a])=>()=>block(k,[...a].sort(latest),c,h)):by([...l].sort(latest),'ym').sort((a,b)=>b.k.localeCompare(a.k)).map(m=>()=>block(ymText(m.k),m.l)),$('dlg'));
    return sheet(title,[summary(l,base===undefined?title:base,facts,title),mid,el('h3',{},L('每一笔','All transactions')),box],nav,swap)}
  const list=part?part.map(([k,c,h,a])=>el('div',{className:'mon tone',style:`--h:${h}`},el('div',{className:'side'},ico(c),el('b',{},k),N(pay(a))),el('div',{className:'txs'},[...a].sort(latest).map(row))))
    :by([...l].sort(latest),'ym').sort((a,b)=>b.k.localeCompare(a.k)).map(m=>el('div',{className:'mon'},el('div',{className:'side'},el('b',{},ymText(m.k)),N(pay(m.l))),el('div',{className:'txs'},m.l.map(row))));
  sheet(title,[summary(l,base===undefined?title:base,facts,title),mid,el('h3',{},L('每一笔','All transactions')),...list],nav,swap);
}
function month(k,swap,only){const ok=t=>mine(t)&&(!only||t.q===only),at=k=>TX.filter(t=>t.ym===k&&ok(t)),l=at(k),p=ymAdd(k,-1),n=ymAdd(k,1),all=TX.filter(ok).map(t=>t.ym).sort(),go=k=>k>=all[0]&&k<=all.at(-1)?()=>month(k,true,only):null,t=ymText(k)+(S.a==null?'':C+card(S.a))+(only?C+CASH[only]:''),nav=[go(p),go(n)];
  if(!l.length)return sheet(t,[el('p',{style:'padding:30px 4px'},L('这个月没有支出。','No spending this month.'))],nav,swap);
  view(t,l,{facts:q=>{const o=at(p).filter(t=>k!==asof.slice(0,7)||DONE===MM||+t.d.slice(8)<=DD),d=value(l,q)-value(o,q);return at(p).length?[[L('环比'+(d>=0?'多':'少'),(d>=0?'Up':'Down')+' MoM'),R(Math.abs(d),q||'USD'),null,L('环比','MoM'),d>=0?'↑':'↓']]:[]},nav,swap,base:''})}
$('dlg').onclick=e=>{if(e.target===$('dlg'))$('dlg').close()};
const HUES=['#0b6b4f','#743a7e','#006b7a','#8a5200','#51408f'],accent=()=>S.y?HUES[years.indexOf(S.y)%HUES.length]:'#294795';
function render(){document.documentElement.style.setProperty('--ac',accent());
  const l=pick(),y=scrollY;
  // 英文界面只留标志里的图形，名字另写
  const logo=()=>{const s=$('logo').content.firstElementChild.cloneNode(true);if(!EN)return[s];s.setAttribute('viewBox','0 0 512 512');s.setAttribute('aria-hidden','true');return[s,'Where it went']};
  if(PH())return phone(l,logo,y);
  $('app').replaceChildren(el('nav',{className:'bar','aria-label':L('年份','Year')},el('h1',{},...logo()),[null,...years].map(k=>el('button',{'aria-pressed':S.y===k,onclick:()=>set({y:k})},k||L('全部','All'))),el('div',{className:'tail'},el('p',{className:'mute'},L('更新到 ','Updated ')+long(asof)),el('button',{className:'lang',lang:L('en','zh'),'aria-label':L('Switch to English','切换到中文'),onclick:swap},L('EN','中文')))),
    el('div',{className:'page'},el('div',{className:'l'},[hero(l),cats(l),travel(l),eat(l)]),el('div',{className:'r'},[wallet(),soft(),slip(l)])),
    el('div',{className:'txh'},el('div',{},el('h2',{},L('每一笔','All transactions')),el('span',{className:'mute',id:'cnt'})),el('input',{id:'q',type:'search',value:S.q,placeholder:L('搜商家、类别或银行卡','Search merchants, categories or cards'),'aria-label':L('搜商家、类别或银行卡','Search merchants, categories or cards'),oninput:e=>{S.q=e.target.value;drawList()}})),el('div',{id:'list'}));
  fit();drawList();scrollTo(0,y);
}
/* 手机 */
// 对照表：每种货币一列，每项一行。能点开的行名带箭头，点行名看第一列的
function table(cols){
  const key=r=>r[3]||r[0],rows=[...new Set(cols.flatMap(c=>c.rows.map(key)))];
  return el('div',{className:'tb',style:`--cols:${cols.length}`},cols.length>1&&[el('span'),...cols.map(c=>el(c.f?'button':'span',{className:'th',onclick:c.f},c.t))],
    rows.flatMap(k=>{const x=cols.map(c=>c.rows.find(r=>key(r)===k)),go=x.find(r=>r&&r[2]);return[el(go?'button':'span',{className:'k',onclick:go&&go[2]},k),...x.map((r,i)=>el(r&&r[2]?'button':'span',{className:'n','aria-label':r?`${cols[i].t} ${r[0]} ${r[1]}`:null,onclick:r&&r[2]},r?[r[4]&&el('i',{},r[4]),r[1]].filter(Boolean):'–'))]}));
}
// q 不写就是两种货币合计，折成美元来画
const inOne=(cols,q)=>q?cols:cols.map(b=>({...b,v:{USD:b.l.length?both(b.l,'USD'):0}}));
// 一年：十二根柱子。全部年份：一年一组细柱，下面写那一年的合计，点一组就看那一年
function yearly(k,q,open){
  const p=q||'USD',mine=y=>inOne([...Array(12)].map((_,i)=>{const m=`${y}-${String(i+1).padStart(2,'0')}`,x=k.filter(t=>t.ym===m);return{k:m,t:i+1,n:ymText(m),l:x,v:{[p]:sum(x)}}}),q);
  if(S.y)return posts(mine(S.y),p,open,q?64:56);
  const M=years.map(mine),mx=Math.max(...M.flat().map(b=>b.v[p]),1);
  return el('div',{className:'groups'},years.map((y,j)=>el('button',{onclick:()=>set({y})},el('span',{className:'g','aria-hidden':'true'},M[j].map(b=>el('i',{style:lift(b.v[p],mx,56)}))),el('b',{},y),el('span',{className:'n'},M[j].some(b=>b.l.length)?R(M[j].reduce((s,b)=>s+b.v[p],0),p):'–'))));
}
// 明细里的柱子：不超过十二个月的逐根写月份。按天或月份更多时，手机按住滑动来看
function run(k,q,title){
  const{one,cols}=spans(k),p=q||'USD',open=b=>view(title?title+C+b.n:b.n,b.l);if(cols.length<2)return null;
  const cross=cols[0].k.slice(0,4)!==cols.at(-1).k.slice(0,4);
  return cols.length<13?posts(inOne(cols,q).map((b,i)=>({...b,t:cross&&(!i||b.k.slice(5)==='01')?b.k.slice(2,4)+'/'+ +b.k.slice(5):+b.k.slice(5)})),p,open,q?64:56):PH()?scrub(inOne(cols,q),p,open,one):thin(inOne(cols,q),p,open,one);
}
const lift=(v,mx,H)=>`height:${v>0?Math.max(v/mx*H,2).toFixed(1):0}px`;
function thin(cols,q,open,one){
  const at=marks(one,(sheetW()-110)*(WIDE()?.5:1)/cols.length);
  return posts(cols.map((b,i)=>({...b,t:at(b,i)?b.t:'\u00a0'})),q,open,56,' thin');
}
// 柱子够宽，直接点开
function posts(cols,q,open,h,c=''){const H=PH()?h:72;const mx=Math.max(...cols.map(b=>b.v[q]||0),1);
  return el('div',{className:'posts'+c,style:`--h:${H+22}px`},cols.map(b=>el('button',{disabled:!b.l.length,'aria-label':`${b.n} ${payT(b.l)}`,onclick:()=>open(b)},el('span',{className:'n'},b.v[q]?R(b.v[q],q):''),el('i',{style:lift(b.v[q],mx,H)}),el('b',{},b.t))))}
// 柱子太细点不准：按住左右滑，上面一行跟着写是哪天、多少钱，点那一行看明细。先指着最高的那根
function scrub(cols,q,open,one){
  const mx=Math.max(...cols.map(b=>b.v[q]||0),1),bars=cols.map(b=>el('button',{tabIndex:-1,disabled:!b.l.length,'aria-label':`${b.n} ${payT(b.l)}`,onclick:()=>open(b)},el('i',{style:lift(b.v[q],mx,60)}))),box=el('div',{className:'scrub'},bars),read=el('button',{className:'read',onclick:()=>open(cur)});let cur;
  const say=b=>{if(!b||b===cur)return;cur=b;bars.forEach((n,i)=>n.classList.toggle('on',cols[i]===b));read.replaceChildren(el('span',{},b.n),el('b',{className:'n'},fmt(b.v[q],q)))};
  const near=e=>{const r=box.getBoundingClientRect(),p=(e.clientX-r.left)/r.width*cols.length-.5;return cols.map((b,i)=>[Math.abs(i-p),b]).filter(x=>x[1].l.length).sort((a,b)=>a[0]-b[0])[0][1]};
  box.onpointerdown=e=>say(near(e));box.onpointermove=e=>{say(near(e))};
  say(cols.reduce((a,b)=>(b.v[q]||0)>(a.v[q]||0)?b:a));
  const n=cols.length,mark=one?[[0,1],[9,10],[19,20],[n-1,n]]:cols.map((b,i)=>[i,L(b.k.slice(0,4)+'年',b.k.slice(0,4)),b.k.slice(5)==='01']).filter(x=>x[2]);
  return[read,box,el('div',{className:'axis'},mark.map(([i,t])=>el('span',{style:`left:${((i+.5)/n*100).toFixed(2)}%`},t)))];
}
// 深色总额卡：总数和合计的柱子、对照表，再是每种货币。总览里每种货币也画柱子，明细里只写金额，点进去再看
function purse(cls,name,l,rows,chart,open){
  const qs=held(l),two=qs.length>1,all=two&&!DATA.no_rate,cap=q=>L(CASH[q],q==='USD'?'Dollars':'Yuan'),f=open&&(()=>view(name,l));
  const see=q=>()=>view((open||name)+C+CASH[q],of(l,q));
  return el('section',{className:'box hero '+cls},(all||!two)&&el(f?'button':'div',{className:'sum',onclick:f},el('span',{className:'t'},cls==='o1'?name:L('合计','Total')),el('span',{className:'n big'},all?fmt(both(l,'USD'),'USD'):qs.length?fmt(sum(l),qs[0]):fmt(0)),all&&el('span',{className:'n as'},'≈ '+fmt(both(l,'CNY'),'CNY'))),
    all&&chart(l,null),l.length>0&&table([...(all?[{t:L('合计','Total'),f,rows:rows(null)}]:[]),...qs.map(q=>({t:cap(q),f:two&&see(q),rows:rows(q)}))]),
    qs.map(q=>{const k=of(l,q),c=chart(k,q);return(two||c)&&el('div',{className:'cur'},two&&el('button',{className:'ct',onclick:see(q)},el('span',{},L(CASH[q],CASH[q][0].toUpperCase()+CASH[q].slice(1))),el('b',{className:'n'},fmt(sum(k),q))),c)}));
}
function pocket(l){
  const pre=S.a==null?'':card(S.a)+C,name=pre+L((S.y?S.y+'年':'')+'总支出','Total spent'+(S.y?`, ${S.y}`:'')),each=pre+L(S.y?S.y+'年':'全部',S.y||'All years');
  return purse('o1',name,l,q=>numbers(l,q,q&&held(l).length>1?each+C+CASH[q]:name),(k,q)=>yearly(k,q,b=>month(b.k,false,q&&held(l).length>1?q:null)),each);
}
function pocketTotals(l,title,facts,name){
  return purse('in',name,l,q=>briefs(q?of(l,q):l,q,title,facts),(k,q)=>q&&held(l).length>1&&!DATA.no_rate?null:run(k,q,title));
}
const spot={};
function phone(l,logo,y){
  history.replaceState(history.state,'',here());
  const go=t=>{if(t===S.t)return scrollTo({top:0,behavior:'smooth'});spot[S.t]=scrollY;S.t=t;render();scrollTo(0,spot[t]||0)};
  const find=S.t==='list'&&el('input',{id:'q',type:'search',enterKeyHint:'search',value:S.q,placeholder:L('搜商家、类别或银行卡','Search merchants, categories or cards'),'aria-label':L('搜商家、类别或银行卡','Search merchants, categories or cards'),oninput:e=>{S.q=e.target.value;drawList();if(scrollY>$('top').offsetTop)scrollTo(0,$('top').offsetTop)}});
  const body={home:()=>[hero(l),wallet(),slip(l)],kinds:()=>[cats(l),eat(l),soft()],map:()=>[travel(l)||el('p',{className:'none'},L('没有带地点的支出。','No spending with a place.'))],list:()=>[el('p',{className:'mute',id:'cnt'}),el('div',{id:'list'})]}[S.t]();
  $('app').replaceChildren(el('header',{className:'brand'},el('h1',{},...logo()),el('p',{className:'mute'},L('更新到 ','Updated ')+day(asof)),el('button',{className:'lang',lang:L('en','zh'),'aria-label':L('Switch to English','切换到中文'),onclick:swap},L('EN','中文'))),
    el('div',{id:'top'},el('nav',{className:'yrs','aria-label':L('年份','Year')},[null,...years].map(k=>el('button',{'aria-pressed':S.y===k,onclick:()=>set({y:k})},k||L('全部','All')))),S.a!=null&&el('button',{className:'only',style:`--c:${TONE[S.a]}`,'aria-label':L('看全部银行卡','Show all cards'),onclick:()=>set({a:null})},el('span',{className:'cut'},L('只看 ','Only ')+card(S.a)),arrow('M6 6l12 12M18 6L6 18')),find),
    el('div',{className:'page'},body),
    el('nav',{className:'tabs','aria-label':L('版面','Sections')},TABS.map(([t,n,d])=>el('button',{'aria-current':S.t===t?'page':null,onclick:()=>go(t)},arrow(d),el('span',{},n)))));
  const yr=document.querySelector('.yrs'),on=yr.querySelector('[aria-pressed=true]');yr.scrollLeft=on.offsetLeft-(yr.clientWidth-on.offsetWidth)/2;
  document.documentElement.style.setProperty('--top',$('top').offsetHeight+'px');
  fit();drawList();scrollTo(0,y);
}
// 右栏的「最大的几笔」按左栏高度决定列几条，两栏底部对齐
// 盘子按卡片宽度排：宽的排一排，次数多的大一些；窄的排两排，一样大，上下对齐。每排都从左边铺到右边，不够一排的不显示
function plates(){
  const box=document.querySelector('.plates');if(!box)return;
  const all=[...box.children],W=box.clientWidth,gap=PH()?10:14,per=Math.max(3,Math.min(8,Math.floor((W+gap)/108))),two=per<6&&all.length>=per*2,k=Math.min(per,all.length),on=all.slice(0,two?per*2:k);
  const w=on.map(n=>two?1:+n.dataset.w),tot=two?per:w.reduce((a,b)=>a+b,0);
  all.forEach(n=>n.hidden=!on.includes(n));on.forEach((n,i)=>n.style.setProperty('--d',Math.min(160,Math.floor((W-gap*(k-1))*w[i]/tot*10)/10)+'px'));
  box.style.gridTemplateColumns=two?`repeat(${per},auto)`:`repeat(${k},auto)`;
}
// 一组卡片的总数用同一个字号，最宽的那张放得下为止
function snug(root=document){
  // 手机卡片里的几个名字，写得下几个就写几个，不写半个
  if(PH()){for(const n of root.querySelectorAll('.cat>small'))for(let a=n.textContent.split(L('、',', '));a.length>1&&n.scrollWidth>n.clientWidth;n.textContent=a.join(L('、',', ')))a.pop();
    for(const box of root.querySelectorAll('.cats')){box.style.removeProperty('--t');const t=Math.min(1,...[...box.querySelectorAll('.ti')].map(n=>n.clientWidth/n.scrollWidth));if(t<1)box.style.setProperty('--t',(Math.floor(t*100)/100-.01).toFixed(2))}return}
  for(const box of root.querySelectorAll('.cats')){box.style.removeProperty('--z');const z=Math.min(1,...[...box.querySelectorAll('.top>.n')].map(n=>n.clientWidth/n.scrollWidth));if(z<1)box.style.setProperty('--z',(Math.floor(z*100)/100).toFixed(2))}}
function fit(){plates();snug();if(PH())return;const least=WIDE()?5:8;const rows=[...document.querySelectorAll('.page .slip .li')];rows.forEach((n,i)=>n.hidden=i>=least);if(innerWidth<=1080)return;
  const h=c=>[...document.querySelector(c).children].reduce((s,n)=>s+n.offsetHeight+20,0),p=document.querySelector('.page');p.style.alignItems='start';p.classList.add('raw');
  const L=h('.l');for(const n of rows.slice(least)){n.hidden=false;if(h('.r')>L+20){n.hidden=true;break}}p.style.alignItems='';p.classList.remove('raw')}
const band=()=>PH()?0:innerWidth<=1080?1:WIDE()?3:2;let was=band();addEventListener('resize',()=>{if(band()!==was){was=band();render()}else fit();for(const n of document.querySelectorAll('#sh .hero'))if(n.again)n.replaceWith(n.again())});
let lastScroll=-1e4;addEventListener('scroll',()=>lastScroll=performance.now(),{passive:true});
render();
