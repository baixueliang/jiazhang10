(function(){
  'use strict';
  var KEY='jz10-v4', COLORS=['#2C4435','#B0593C','#5E6E8C','#8A6E3F','#6B7A4A'];
  var THEMES=[{id:'pine',name:'墨绿',dots:['#2C4435','#E2A93B','#B0593C']},
              {id:'indigo',name:'靛青',dots:['#2C3A5E','#D9A94B','#9C5A48']},
              {id:'clay',name:'砖红',dots:['#4A2F28','#D79A3E','#A9553A']}];
  var PLANTS=[
    {id:'pot',name:'小盆栽',thumb:'assets/pot-3.png'},
    {id:'cactus',name:'仙人掌',thumb:'assets/cactus-3.png'},
    {id:'sunflower',name:'向日葵',thumb:'assets/sunflower-3.png'},
    {id:'tulip',name:'郁金香',thumb:'assets/tulip-3.png'},
    {id:'succulent',name:'多肉',thumb:'assets/succulent-3.png'},
    {id:'clover',name:'三叶草',thumb:'assets/clover-3.png'},
    {id:'strawberry',name:'草莓',thumb:'assets/strawberry-3.png'},
    {id:'dandelion',name:'蒲公英',thumb:'assets/dandelion-3.png'},
    {id:'lavender',name:'薰衣草',thumb:'assets/lavender-3.png'},
    {id:'bamboo',name:'竹子',thumb:'assets/bamboo-3.png'},
    {id:'tomato',name:'小番茄',thumb:'assets/tomato-3.png'},
    {id:'lily',name:'铃兰',thumb:'assets/lily-3.png'},
    {id:'rose',name:'玫瑰',thumb:'assets/rose-3.png'},
    {id:'monstera',name:'龟背竹',thumb:'assets/monstera-3.png'},
    {id:'osmanthus',name:'桂花',thumb:'assets/osmanthus-3.png'}
  ];
  function plantImg(i){return 'assets/'+data.plant+'-'+(i+1)+'.png'}
  var STAGES=[
    {r:0.00,name:'种子',sub:'还埋在土里',img:'',say:'留一道最想弄懂的题，今晚合上书，先重做它一遍。'},
    {r:0.26,name:'发芽',sub:'两片叶子出来了',img:'',say:'回看的题多起来了。别急着抄，先认出错在哪一步。'},
    {r:0.50,name:'花苞',sub:'快开了',img:'',say:'过半了。每道题补一句下次怎么防，写成能做的动作。'},
    {r:0.76,name:'开花',sub:'这本子快合上了',img:'',say:'剩下的题不多了，做对的划掉，别把整本再抄一遍。'}
  ];
  var GATE_R=[0.23,0.47,0.70,1.00], GATE_T=['手停下来了','脑子开始走一遍','第一道他自己会了','这本子可以合上了'];

  var grid=document.getElementById('grid'), seenEl=document.getElementById('seen'), pctEl=document.getElementById('pct'),
      barfill=document.getElementById('barfill'), stageImg=document.getElementById('stageImg'),
      stageName=document.getElementById('stageName'), stageSub=document.getElementById('stageSub'), stageSay=document.getElementById('stageSay'),
      gatesEl=document.getElementById('gates'), rankRows=document.getElementById('rankRows'), membersEl=document.getElementById('members'),
      booksEl=document.getElementById('books'), monthCard=document.getElementById('monthCard'), mdate=document.getElementById('mdate'),
      mimg=document.getElementById('mimg'), mnum=document.getElementById('mnum'), mok=document.getElementById('mok'),
      magain=document.getElementById('magain'), mnone=document.getElementById('mnone'), mask=document.getElementById('mask'),
      sheetTitle=document.getElementById('sheetTitle'), memMask=document.getElementById('memMask'), memName=document.getElementById('memName'),
      grow=document.getElementById('grow'), shotBtn=document.getElementById('shotBtn'), delBtn=document.getElementById('delBtn'),
      picker=document.getElementById('picker'), sprev=document.getElementById('sprev'), sprevImg=document.getElementById('sprevImg'),
      bookMask=document.getElementById('bookMask'), bookName=document.getElementById('bookName'),
      dStart=document.getElementById('dStart'), dEnd=document.getElementById('dEnd'), dNote=document.getElementById('dNote'),
      rankCard=document.querySelector('.rank'), plantCard=document.querySelector('.plant'), noteEl=document.querySelector('.note'),
      monthTitle=monthCard.querySelector('h2'), quoteEl=monthCard.querySelector('.quote');
  var tSeen=document.getElementById('tSeen'), tOk=document.getElementById('tOk'), tLeft=document.getElementById('tLeft');

  var db=null, urls={}, cur=-1, toastTimer=null, pendingStatus=null, renaming=null;
  var skinMask=document.getElementById('skinMask'), renameMask=document.getElementById('renameMask'),
      renameInput=document.getElementById('renameInput'), themeRow=document.getElementById('themeRow'), styleRow=document.getElementById('styleRow');
  var h1=document.querySelector('h1'), subEl=document.querySelector('.sub'), boardTape=document.querySelector('.board .tape');
  var UA='<svg viewBox="0 0 100 9" preserveAspectRatio="none"><path d="M2,6 C24,3 52,8 98,4" stroke="#E2A93B" stroke-width="3" fill="none" stroke-linecap="round"/></svg>';
  function renderHead(){
    var b=book();
    var st=bookStart(b), en=bookEnd(b);
    if(b.type==='month'){
      var ms=bookStart(b), nowD=new Date();
      var isCur=!!ms&&ms.getFullYear()===nowD.getFullYear()&&ms.getMonth()===nowD.getMonth();
      h1.innerHTML='<span class="u">'+(isCur?'这个月':(ms.getMonth()+1)+'月')+UA+'</span>';
      subEl.innerHTML='合上书，重做一遍。<br>点一格，记下这次是过了，还是还得再来。';
      boardTape.textContent=isCur?'一天一格 · 合上书才算':((ms.getMonth()+1)+'月 · 一天一格');
    }else if(b.type==='term'){
      h1.innerHTML='<span class="u">'+b.name+UA+'</span>';
      subEl.innerHTML='从第一天到最后一天，一天一格。<br>哪天空着，也算数。';
      boardTape.textContent=b.name+' · '+(st.getMonth()+1)+'.'+st.getDate()+'–'+(en.getMonth()+1)+'.'+en.getDate();
    }else{
      h1.innerHTML='先铺<span class="u">三十格'+UA+'</span>';
      subEl.innerHTML='一格是一道题的一次回看。<br>点一格，记下这次<b>过了</b>，还是<b>还得再来</b>。';
      boardTape.textContent='三十格 · 一格一道题';
    }
  }

  function toast(msg){
    var t=document.getElementById('toast');t.textContent=msg;t.classList.add('on');
    if(toastTimer)clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){t.classList.remove('on')},2800);
  }
  function pad(n){return n<10?'0'+n:''+n}
  function fmt(d){return (d.getMonth()+1)+'月'+d.getDate()+'日'}
  function ymd(d){return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())}
  function parseYmd(s){var a=s.split('-');return new Date(+a[0],+a[1]-1,+a[2])}
  function dayDiff(a,b){return Math.round((b-a)/86400000)}
  function addDays(d,n){var x=new Date(d.getTime());x.setDate(x.getDate()+n);return x}

  function openDB(){
    return new Promise(function(res){
      try{
        var req=indexedDB.open('jz10-photos',1);
        req.onupgradeneeded=function(e){var d=e.target.result;if(!d.objectStoreNames.contains('shots'))d.createObjectStore('shots')};
        req.onsuccess=function(e){db=e.target.result;res(db)};
        req.onerror=function(){res(null)};
      }catch(err){res(null)}
    });
  }
  function dbPut(k,blob){return new Promise(function(res){if(!db)return res(false);var t=db.transaction('shots','readwrite');t.objectStore('shots').put(blob,k);t.oncomplete=function(){res(true)};t.onerror=function(){res(false)}})}
  function dbGet(k){return new Promise(function(res){if(!db)return res(null);var t=db.transaction('shots','readonly'),r=t.objectStore('shots').get(k);r.onsuccess=function(){res(r.result||null)};r.onerror=function(){res(null)}})}
  function dbDel(k){return new Promise(function(res){if(!db)return res(false);var t=db.transaction('shots','readwrite');t.objectStore('shots').delete(k);t.oncomplete=function(){res(true)};t.onerror=function(){res(false)}})}

  /* ---------- 数据 ---------- */
  var data=null;
  function blankCells(n){var c=[];for(var i=0;i<n;i++)c.push(null);return c}
  function uid(pre){return pre+Math.random().toString(36).slice(2,7)}
  function daysInMonth(y,m){return new Date(y,m+1,0).getDate()}
  function firstOfMonth(){var t=new Date();return new Date(t.getFullYear(),t.getMonth(),1)}
  function defBook(){
    var t=firstOfMonth();
    return {id:'b0',name:'这个月',type:'month',size:daysInMonth(t.getFullYear(),t.getMonth()),
      start:ymd(t),end:null,byMember:{}};
  }
  function ensureMemberCells(b,mid){
    if(!b.byMember[mid]||b.byMember[mid].length!==b.size)b.byMember[mid]=blankCells(b.size);
    return b.byMember[mid];
  }
  function load(){
    try{
      var o=JSON.parse(localStorage.getItem(KEY)||'null');
      if(o&&o.books&&o.books.length)data=o;
    }catch(e){}
    if(!data){
      data={activeBook:'b0',activeMember:'m1',members:[{id:'m1',name:'我家',color:COLORS[0]}],books:[defBook()]};
    }
    if(!data.members||!data.members.length)data.members=[{id:'m1',name:'我家',color:COLORS[0]}];
    if(!data.books.some(function(b){return b.id===data.activeBook}))data.activeBook=data.books[0].id;
    if(!data.members.some(function(m){return m.id===data.activeMember}))data.activeMember=data.members[0].id;
    if(!data.theme)data.theme='pine';
    if(!data.plant)data.plant='pot';
    if(!data.garden)data.garden=[];
    var migrated=false;
    (data.books||[]).forEach(function(b){
      if(b.cells&&b.cells.length&&!b.byMember){b.byMember={};b.byMember[data.members[0].id]=b.cells}
      if(b.cells&&b.cells.length){delete b.cells;migrated=true}
    });
    if(rollMonth()){try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){}}
    else if(migrated){try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){}}
  }
  function rollMonth(){
    var now=new Date(), k=ymd(firstOfMonth());
    if(data.books.some(function(b){return b.type==='month'&&b.start===k}))return false;
    var olds=data.books.filter(function(b){return b.type==='month'&&b.start&&b.start<k});
    var empty=null;
    for(var i=0;i<olds.length;i++){
      var bm=olds[i].byMember||{},used=false;
      for(var mid in bm){if(bm[mid])for(var j=0;j<bm[mid].length;j++){if(bm[mid][j]){used=true;break}}}
      if(!used){empty=olds[i];break}
    }
    if(empty){
      empty.start=k;empty.size=daysInMonth(now.getFullYear(),now.getMonth());
      empty.byMember={};empty.harvested=false;empty.name='这个月';
      return true;
    }
    olds.forEach(function(b){var s=parseYmd(b.start);if(s&&b.name==='这个月')b.name=(s.getMonth()+1)+'月'});
    var nb={id:uid('b'),name:'这个月',type:'month',size:daysInMonth(now.getFullYear(),now.getMonth()),start:k,end:null,byMember:{}};
    data.books.push(nb);
    /* 只铺好本子，不抢用户当前选中的那本 */
    if(!data.books.some(function(x){return x.id===data.activeBook}))data.activeBook=nb.id;
    return true;
  }
  function save(){try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){};submitScore();if(window.JZ&&window.JZ.cloudPush)window.JZ.cloudPush()}
  function book(){return data.books.filter(function(b){return b.id===data.activeBook})[0]}
  function me(){return data.members.filter(function(m){return m.id===data.activeMember})[0]||data.members[0]}
  function isTerm(b){return b.type==='term'}
  function isDate(b){return b.type==='term'||b.type==='month'}
  function bookStart(b){return isDate(b)&&b.start?parseYmd(b.start):null}
  function bookEnd(b){var st=bookStart(b);return st?addDays(st,(b.size||0)-1):null}
  function cells(){return ensureMemberCells(book(),me().id)}
  function photoKey(b,i){return b.id+'|'+me().id+'|'+i}
  function seen(cs){var n=0;cs.forEach(function(c){if(c&&(c.s==='ok'||c.s==='again'))n++});return n}
  function counts(cs){var o=0,a=0,n=0;cs.forEach(function(c){if(!c)return;if(c.s==='ok')o++;else if(c.s==='again')a++;else if(c.s==='none')n++});return {ok:o,again:a,none:n}}
  function stageOf(n,size){var r=size?n/size:0;var idx=0;for(var i=0;i<STAGES.length;i++)if(r>=STAGES[i].r)idx=i;return idx}
  function dayLabel(b,i){
    if(!isDate(b))return String(i+1);
    var d=addDays(parseYmd(b.start),i);return String(d.getDate());
  }

  /* ---------- 渲染 ---------- */
  function renderBooks(){
    booksEl.innerHTML='';
    data.books.forEach(function(b){
      var d=document.createElement('div');d.className='book'+(b.id===data.activeBook?' on':'');
      d.setAttribute('role','button');
      var nm=document.createElement('span');nm.textContent=b.name;
      var bt=document.createElement('span');bt.className='bt';bt.textContent=(b.size||0)+'天';
      d.appendChild(nm);d.appendChild(bt);
      var lp=null;
      d.addEventListener('touchstart',function(){
        lp=setTimeout(function(){lp=null;openBookMenu(b.id)},650);
      },{passive:true});
      ['touchend','touchmove','touchcancel'].forEach(function(ev){
        d.addEventListener(ev,function(){if(lp){clearTimeout(lp);lp=null}},{passive:true});
      });
      d.addEventListener('click',function(){data.activeBook=b.id;calYM=null;save();renderAll()});
      booksEl.appendChild(d);
    });
    var add=document.createElement('button');add.className='addbook';add.type='button';add.textContent='+ 新本子';
    add.addEventListener('click',function(){
      var t=new Date();rpSet(t,addDays(t,20));
      bookName.value='';updNote();bookMask.classList.add('on');
    });
    booksEl.appendChild(add);
  }

  /* ---------- 书签菜单 ---------- */
  var bookMenuMask=document.getElementById('bookMenuMask'), bookRenameMask=document.getElementById('bookRenameMask'),
      bookRenameInput=document.getElementById('bookRenameInput'), bmTitle=document.getElementById('bmTitle');
  var menuBookId=null, swallowTap=false;
  document.addEventListener('click',function(e){
    if(!swallowTap)return;swallowTap=false;
    e.preventDefault();e.stopPropagation();
  },true);
  function openBookMenu(id){
    var b=data.books.filter(function(x){return x.id===id})[0];if(!b)return;
    menuBookId=id;bmTitle.textContent=b.name+' · '+(b.size||0)+'天';
    bookMenuMask.classList.add('on');
    swallowTap=true;setTimeout(function(){swallowTap=false},520);
  }
  document.getElementById('bmCancel').addEventListener('click',function(){bookMenuMask.classList.remove('on')});
  document.getElementById('bmRename').addEventListener('click',function(){
    var b=data.books.filter(function(x){return x.id===menuBookId})[0];if(!b)return;
    bookMenuMask.classList.remove('on');
    bookRenameInput.value=b.name;bookRenameMask.classList.add('on');
  });
  document.getElementById('brCancel').addEventListener('click',function(){bookRenameMask.classList.remove('on')});
  document.getElementById('brSave').addEventListener('click',function(){
    var b=data.books.filter(function(x){return x.id===menuBookId})[0];if(!b)return;
    var v=(bookRenameInput.value||'').trim();if(!v){toast('名字不能空着');return}
    b.name=v.slice(0,8);save();bookRenameMask.classList.remove('on');renderAll();toast('改好了');
  });
  var delArm=0,delTimer=null;
  document.getElementById('bmDelete').addEventListener('click',function(){
    var b=data.books.filter(function(x){return x.id===menuBookId})[0];if(!b)return;
    if(data.books.length<2){toast('这是唯一一个本子，建一个新的再删它');return}
    var btn=this;
    if(Date.now()-delArm>2600){
      delArm=Date.now();btn.textContent='再点一次，删掉「'+b.name+'」';
      clearTimeout(delTimer);
      delTimer=setTimeout(function(){delArm=0;btn.textContent='删掉这个本子'},2600);
      return;
    }
    clearTimeout(delTimer);delArm=0;btn.textContent='删掉这个本子';
    var gone=b;
    data.books=data.books.filter(function(x){return x.id!==gone.id});
    data.garden=(data.garden||[]).filter(function(pp){return pp.bid!==gone.id});
    if(data.activeBook===gone.id)data.activeBook=data.books[0].id;
    calYM=null;save();bookMenuMask.classList.remove('on');renderAll();toast('已删掉「'+gone.name+'」');
    sweepPhotos(gone.id);
  });
  function sweepPhotos(bid){
    if(!db)return;
    try{
      var t=db.transaction('shots','readwrite'),st=t.objectStore('shots');
      var rq=st.openKeyCursor();
      rq.onsuccess=function(){
        var c=rq.result;
        if(!c)return;
        if(String(c.key).indexOf(bid+'|')===0)st.delete(c.key);
        c.continue();
      };
    }catch(e){}
  }

  function renderMembers(){
    membersEl.innerHTML='';
    membersEl.style.display='flex';
    data.members.forEach(function(m){
      var d=document.createElement('div');
      d.className='mem'+(m.id===data.activeMember?' on':'');
      d.setAttribute('role','button');
      var av=document.createElement('span');av.className='av';av.style.background=m.color;
      av.textContent=m.name.length>1?m.name.slice(-1):m.name.slice(0,1);
      var nm=document.createElement('span');nm.className='nm';nm.textContent=m.name;
      var cs=ensureMemberCells(book(),m.id);
      var cnt=document.createElement('span');cnt.textContent=seen(cs)+(isDate(book())?'天':'格');
      d.appendChild(av);d.appendChild(nm);d.appendChild(cnt);
      var mpress=null;
      d.addEventListener('touchstart',function(){
        mpress=setTimeout(function(){
          mpress=null;
          renaming=m.id;renameInput.value=m.name;renameMask.classList.add('on');
          swallowTap=true;setTimeout(function(){swallowTap=false},520);
        },650);
      },{passive:true});
      ['touchend','touchmove','touchcancel'].forEach(function(ev){
        d.addEventListener(ev,function(){if(mpress){clearTimeout(mpress);mpress=null}},{passive:true});
      });
      d.addEventListener('click',function(){
        if(m.id===data.activeMember){toast('现在就是「'+m.name+'」的记录 · 长按能改名');return}
        data.activeMember=m.id;calYM=null;save();renderAll();
        toast(seen(ensureMemberCells(book(),m.id))?('换成「'+m.name+'」的记录'):('「'+m.name+'」在这本里还没记过'));
      });
      membersEl.appendChild(d);
    });
    var add=document.createElement('button');add.className='addmem';add.type='button';add.textContent='+';add.setAttribute('aria-label','加一个人');
    add.addEventListener('click',function(){memName.value='';memMask.classList.add('on')});
    membersEl.appendChild(add);
  }

  var calYM=null, calBook=null;
  var calWrap=document.getElementById('calWrap'), calTitle=document.getElementById('calTitle'),
      calSub=document.getElementById('calSub'), boardPlant=document.getElementById('boardPlant');
  function ensureCal(){
    var st=bookStart(book());var d=st||new Date();
    if(!calYM)calYM={y:d.getFullYear(),m:d.getMonth()};
  }
  function ymShift(y,m,n){
    var t=new Date(y,m+n,1);return {y:t.getFullYear(),m:t.getMonth()};
  }
  function monthSlide(y,m,b,st0,size,cs,today){
    var g=document.createElement('div');g.className='calslide calgrid';
    var lead=(new Date(y,m,1).getDay()+6)%7, dim=daysInMonth(y,m);
    for(var p=0;p<lead;p++){var e=document.createElement('div');e.className='cph';g.appendChild(e)}
    for(var d=1;d<=dim;d++){(function(d){
      var dt=new Date(y,m,d), idx=dayDiff(st0,dt), inR=idx>=0&&idx<size;
      if(!inR){
        var de=document.createElement('div');
        de.className='cell off'+(dt.getTime()===today?' today':'');
        var n2=document.createElement('span');n2.className='no';n2.textContent=d;
        de.appendChild(n2);g.appendChild(de);return;
      }
      var c=cs[idx], ss=c?c.s:null, hp=!!(c&&c.p);
      var cls='cell'+(ss?' '+ss:'')+(hp?' hasph':'')+(dt.getTime()===today?' today':'');
      g.appendChild(cellEl(cls,idx,String(d),{s:ss,hasPh:hp,click:function(){openSheet(idx)}}));
    })(d)}
    var used=lead+dim, total=42;
    for(var pad=used;pad<total;pad++){var pe=document.createElement('div');pe.className='cph';g.appendChild(pe)}
    return g;
  }
  var calAnimating=false;
  function goMonth(n){
    if(calAnimating)return;
    if(!isDate(book()))return;
    if(!calYM)ensureCal();
    calAnimating=true;
    grid.classList.add('anim');
    grid.style.transform='translate3d('+(n>0?-66.6667:0)+'%,0,0)';
    setTimeout(function(){
      calYM=ymShift(calYM.y,calYM.m,n);
      grid.classList.remove('anim');
      renderGrid();
      burst(n);
      setTimeout(function(){calAnimating=false},30);
    },300);
  }
  function burst(dir){
    var layer=document.getElementById('pburst');if(!layer)return;
    layer.innerHTML='';
    var cx=dir>0?18:82;
    for(var i=0;i<10;i++){
      (function(i){
        var s=document.createElement('i');
        var size=3+Math.random()*4;
        s.style.width=size+'px';s.style.height=size+'px';
        s.style.left=(cx+(Math.random()*26-13))+'%';
        s.style.top=(30+Math.random()*40)+'%';
        s.style.background=['#E2A93B','#C9A063','#B7C39A','#E6C77A'][i%4];
        s.style.setProperty('--dx',(dir>0?1:-1)*(16+Math.random()*34)+'px');
        s.style.setProperty('--dy',(-18-Math.random()*30)+'px');
        s.style.animationDelay=(i*24)+'ms';
        layer.appendChild(s);
      })(i);
    }
    setTimeout(function(){layer.innerHTML=''},1100);
  }
  document.getElementById('calPrev').addEventListener('click',function(){goMonth(-1)});
  document.getElementById('calNext').addEventListener('click',function(){goMonth(1)});
  document.getElementById('calToday').addEventListener('click',function(){
    var t=new Date(), b=book(), st=bookStart(b), en=bookEnd(b);
    var todayIn=!!(st&&en&&t>=st&&t<=en);
    if(!todayIn){
      if(calYM&&st&&calYM.y===st.getFullYear()&&calYM.m===st.getMonth()){toast('已经在这本的第一天了');return}
      calYM=st?{y:st.getFullYear(),m:st.getMonth()}:{y:t.getFullYear(),m:t.getMonth()};
      renderGrid();toast('回到「'+(b.name||'这本')+'」');
      return;
    }
    if(calYM&&calYM.y===t.getFullYear()&&calYM.m===t.getMonth()){toast('已经在这个月了');scrollCellToday();return}
    calYM={y:t.getFullYear(),m:t.getMonth()};
    renderGrid();
    toast('回到这个月');
  });
  function scrollCellToday(){
    var el=grid.querySelector('.cell.today');
    if(el&&el.scrollIntoView)try{el.scrollIntoView({block:'center',behavior:'smooth'})}catch(e){}
  }
  /* 跟手轮播 */
  (function(){
    var sx=0,sy=0,dx=0,on=false,lock=null,swallow=false;
    var view=document.getElementById('calView');
    view.addEventListener('pointerdown',function(e){
      if(!isDate(book()))return;
      if(e.target.closest('button'))return;
      on=true;lock=null;dx=0;sx=e.clientX;sy=e.clientY;
      grid.classList.remove('anim');
    });
    view.addEventListener('pointermove',function(e){
      if(!on)return;
      var ddx=e.clientX-sx, ddy=e.clientY-sy;
      if(lock===null){
        if(Math.abs(ddx)>Math.abs(ddy)+4)lock='x';
        else if(Math.abs(ddy)>10){on=false;return}
      }
      if(lock!=='x')return;
      dx=ddx;
      grid.style.transform='translate3d(calc(-33.3333% + '+dx+'px),0,0)';
    });
    function up(){
      if(!on)return;on=false;
      var w=view.clientWidth||300;
      if(Math.abs(dx)>10)swallow=true;
      if(dx<-w*0.16)goMonth(1);
      else if(dx>w*0.16)goMonth(-1);
      else{grid.classList.add('anim');grid.style.transform='translate3d(-33.3333%,0,0)';}
      dx=0;
    }
    window.addEventListener('pointerup',up);
    window.addEventListener('pointercancel',up);
    view.addEventListener('click',function(e){
      if(swallow){swallow=false;e.stopPropagation();e.preventDefault()}
    },true);
  })();

  function cellEl(cls,i,label,opts){
    var d=document.createElement('div');
    d.className=cls;d.setAttribute('data-i',i);
    var no=document.createElement('span');no.className='no';no.textContent=label;
    d.appendChild(no);
    if(opts&&opts.hasPh){
      var u=urls[photoKey(book(),i)];
      if(u){var im=document.createElement('img');im.className='ph';im.alt='';im.src=u;d.appendChild(im);d.className+=' hasph'}
    }
    var mk=document.createElement('span');mk.className='mark';
    mk.textContent=opts&&opts.s==='ok'?'✓':(opts&&opts.s==='again'?'↺':(opts&&opts.s==='none'?'—':''));
    d.appendChild(mk);
    if(opts&&opts.click)d.addEventListener('click',opts.click);
    return d;
  }

  function renderGrid(){
    var b=book(), cs=cells(), size=b.size;
    if(calBook!==b.id){calBook=b.id;calYM=null}
    var n=seen(cs), pct=Math.round(n/size*100), okN=0;
    cs.forEach(function(c){if(c&&c.s==='ok')okN++});
    if(tSeen){tSeen.textContent=n;tSeen.dataset.v=n;tOk.textContent=okN;tOk.dataset.v=okN;tLeft.textContent=size-n;tLeft.dataset.v=size-n;var tl=tLeft.parentNode.querySelector('span');if(tl)tl.textContent=isDate(b)?'还空几天':'还空几格'}
    var ts=tSeen.parentNode.querySelector('span');if(ts)ts.textContent=isDate(b)?'记了几天':'回看几道';
    seenEl.textContent=n;
    document.querySelector('.meter span').textContent='/ '+size+(isDate(b)?' 天':' 道');
    barfill.style.width=pct+'%';

    if(!isDate(b)){
      pctEl.textContent=n?pct+'%':'还没铺';
      ['calhead','calwk','calbar'].forEach(function(c){var e=document.querySelector('.'+c);if(e)e.style.display='none'});
      grid.className='grid';grid.style.transform='';
      var cols=(size%6===0)?6:((size%7===0)?7:6);
      grid.style.gridTemplateColumns='repeat('+cols+',1fr)';grid.innerHTML='';
      var next=-1;for(var q=0;q<size;q++){if(!cs[q]){next=q;break}}
      for(var k=0;k<size;k++){(function(k){
        var c=cs[k],ss=c?c.s:null,hp=!!(c&&c.p);
        grid.appendChild(cellEl('cell'+(ss?' '+ss:'')+(hp?' hasph':'')+(k===next?' next':''),k,String(k+1),{s:ss,hasPh:hp,click:function(){openSheet(k)}}));
      })(k)}
      return;
    }

    var ch=document.querySelector('.calhead'), wk=document.querySelector('.calwk'), cb=document.querySelector('.calbar');
    if(ch)ch.style.display='flex';if(wk)wk.style.display='grid';if(cb)cb.style.display='flex';
    ensureCal();
    var y=calYM.y,m=calYM.m;
    var st0=bookStart(b), en0=bookEnd(b);
    pctEl.textContent=n?pct+'%':'还没记';
    calTitle.textContent=y+'年 '+(m+1)+'月';
    var mIn=(new Date(y,m,1)>=st0&&new Date(y,m,1)<=en0)||(new Date(y,m,1)<st0&&new Date(y,m+1,0)>=st0);
    var any=cs.some(function(c){return !!c});
    calSub.className='';
    if(!mIn){calSub.textContent='这个月不在「'+(b.name||'这本')+'」里'}
    else if(any){calSub.textContent='记了 '+n+' 天 · 这本 '+size+' 天'}
    else{
      var tNow=new Date(), inNow=(st0&&en0&&tNow>=st0&&tNow<=en0);
      var tipDay=inNow?null:(st0?st0.getDate():null);
      calSub.textContent='「'+me().name+'」还没开始 · '+(tipDay?('点 '+tipDay+' 号开始'):'点今天那一格');
      calSub.className='empty';
    }
    var ct=document.getElementById('calTodayTxt');
    var tIn=!!(st0&&en0&&new Date()>=st0&&new Date()<=en0);
    if(ct)ct.textContent=(tIn&&mIn)?'回到今天':'回到这本';
    var today=new Date();today.setHours(0,0,0,0);today=today.getTime();
    grid.className='caltrack';grid.style.transform='translate3d(-33.3333%,0,0)';grid.innerHTML='';
    var pm=ymShift(y,m,-1), nm=ymShift(y,m,1);
    grid.appendChild(monthSlide(pm.y,pm.m,b,st0,size,cs,today));
    grid.appendChild(monthSlide(y,m,b,st0,size,cs,today));
    grid.appendChild(monthSlide(nm.y,nm.m,b,st0,size,cs,today));
    if(!cs.some(function(c){return !!c})){
      var cur2=grid.children[1];
      var gd=cur2&&(cur2.querySelector('.cell.today')||cur2.querySelector('.cell:not(.off)')||cur2.querySelector('.cell'));
      if(gd)gd.classList.add('guide');
    }
  }

  function renderPlant(){
    var b=book(), n=seen(cells()), st=STAGES[stageOf(n,b.size)];
    var sIdx=stageOf(n,b.size);
    stageImg.src=plantImg(sIdx);
    var pw=document.getElementById('plantTap');
    if(pw)pw.classList.toggle('idle',sIdx>0);
    stageName.textContent=st.name;stageSub.textContent=st.sub;stageSay.textContent=st.say;
    var pm=document.getElementById('plantMeta');
    if(pm)pm.textContent='这本 '+n+' / '+b.size+(isDate(b)?' 天':' 格');
    plantCard.querySelector('.tape').textContent=isTerm(b)?(b.name+' · 长出来'):'当前本 · 长出来';
    if(boardPlant)boardPlant.src=plantImg(stageOf(n,b.size));
  }

  function renderGates(){
    var b=book(), n=seen(cells()), idx=stageOf(n,b.size);
    gatesEl.innerHTML='';
    var used={}, show=(b.size<5?[0,2,3]:[0,1,2,3]);
    STAGES.forEach(function(st,k){
      if(show.indexOf(k)<0)return;
      var th=b.size<5?(k===0?1:(k===2?Math.max(2,Math.ceil(b.size*0.6)):b.size)):Math.min(b.size,Math.max(1,Math.round(b.size*st.r)));
      if(k>0&&used[th])return;
      used[th]=1;
      var done=n>=th;
      var d=document.createElement('div');
      d.className='gate'+(done?' done':'')+(k===idx?' now':'');
      var tk=document.createElement('span');tk.className='tk';tk.textContent=done?'✓':'';
      var lb=document.createElement('span');lb.className='lb';
      lb.textContent=th+(isDate(b)?' 天':' 格');
      var go=document.createElement('span');go.className='go';
      go.textContent=st.name+((k===idx&&!done)?' · 现在':'')+' · '+st.sub;
      d.appendChild(tk);d.appendChild(lb);d.appendChild(go);
      d.addEventListener('click',function(){if(window.JZ&&window.JZ.growAt)window.JZ.growAt(k)});
      gatesEl.appendChild(d);
    });
  }

  function renderRank(){
    var b=book();
    var rl=document.getElementById('rankLbl');
    var gh=rankCard.querySelector('.hint');
    if(gh&&!onlineOK&&!lbDemo)gh.textContent='只比这台手机里的几个人，不联网、不外传。'+(data.garden&&data.garden.length?('花房已经收了 '+data.garden.length+' 盆。'):'');
    if(rl)rl.style.display='flex';
    if(onlineOK||lbDemo){rankCard.style.display='block';renderOnline();return}
    rankCard.style.display='block';
    var tp=rankCard.querySelector('.tape');
    if(tp)tp.textContent=(b&&b.name?b.name:'这本')+' · 谁最勤';
    var footEl=rankCard.querySelector('.foot');if(footEl)footEl.style.display='block';
    var rows=data.members.map(function(m){
      var cs=ensureMemberCells(b,m.id);
      return {m:m,n:seen(cs),c:counts(cs)};
    }).sort(function(a,b2){return b2.n-a.n||b2.c.ok-a.c.ok});
    var max=1;rows.forEach(function(r){if(r.n>max)max=r.n});
    rankRows.innerHTML='';
    if(rows.length===1){
      var r0=rows[0];
      var solo=document.createElement('div');solo.className='solo';
      solo.innerHTML='现在只有 <b>'+r0.m.name+'</b> 一个人在打卡：回看 <b>'+r0.n+'</b> 道，做对 <b>'+r0.c.ok+'</b> 道。<br>再加一个人，才比得出谁最勤。';
      var btn=document.createElement('button');btn.className='addone';btn.type='button';btn.textContent='＋ 再加一个人';
      btn.addEventListener('click',function(){memName.value='';memMask.classList.add('on')});
      solo.appendChild(document.createElement('div'));solo.appendChild(btn);
      rankRows.appendChild(solo);
      return;
    }
    rows.forEach(function(r,k){
      var d=document.createElement('div');d.className='rrow'+(r.m.id===data.activeMember?' me':'');
      var av=document.createElement('span');av.className='av';av.style.background=r.m.color;
      av.textContent=r.m.name.length>1?r.m.name.slice(-1):r.m.name.slice(0,1);
      var mid=document.createElement('div');mid.className='mid';
      var top=document.createElement('div');top.className='top';
      var nm=document.createElement('span');nm.textContent=r.m.name;top.appendChild(nm);
      if(k===0&&r.n>0){var tag=document.createElement('span');tag.className='tag';tag.textContent='最勤';top.appendChild(tag)}
      var sub=document.createElement('span');sub.style.fontSize='10.5px';sub.style.color='#938C7B';sub.textContent='做对 '+r.c.ok+' · 又错 '+r.c.again;top.appendChild(sub);
      var bar=document.createElement('div');bar.className='rbar';var fill=document.createElement('i');
      fill.style.width=Math.round(r.n/max*100)+'%';bar.appendChild(fill);
      mid.appendChild(top);mid.appendChild(bar);
      var num=document.createElement('div');num.className='num';num.innerHTML=r.n+'<small>道</small>';
      d.appendChild(av);d.appendChild(mid);d.appendChild(num);
      d.addEventListener('click',function(){data.activeMember=r.m.id;save();renderAll()});
      rankRows.appendChild(d);
    });
  }

  function renderMonth(){
    var b=book(), cs=cells(), c=counts(cs), n=seen(cs);
    var filled=cs.filter(function(x){return x}).length;
    monthCard.style.display=(filled===b.size)?'block':'none';
    noteEl.style.display=isTerm(b)?'none':'block';
    if(filled!==b.size)return;
    if(isTerm(b)){
      mdate.textContent=b.start.replace(/-/g,'.')+' – '+b.end.replace(/-/g,'.');
      monthTitle.textContent=b.name+' · 结课';
      quoteEl.innerHTML='这个本子<br>过完了';
    }else{
      var d=new Date();
      mdate.textContent=fmt(d);
      monthTitle.textContent='错题本 · 这个月';
      quoteEl.innerHTML='抄十遍<br>不如合上书做一遍';
      noteEl.style.display='block';
    }
    mimg.src=plantImg(stageOf(n,b.size));
    mnum.textContent=n;mok.textContent=c.ok;magain.textContent=c.again;mnone.textContent=c.none;
  }

  function renderGarden(){
    renderHarvest();
    var c=document.getElementById('gCount'),box=document.getElementById('gPots'),tip=document.getElementById('gTip');
    if(!c)return;
    var g=data.garden||[];
    c.textContent=g.length;
    box.innerHTML='';
    if(!g.length){
      box.innerHTML='<span class="gempty">还没有收下来的盆。</span>';
      tip.textContent='把这一本记满，就能收一盆进来。';
    }else{
      g.slice(-12).forEach(function(it){
        var im=document.createElement('img');im.alt='';im.src='assets/'+(it.pid||'pot')+'-4.png';
        im.title=(it.name||'')+' · '+(it.days||'')+'天';
        box.appendChild(im);
      });
      tip.textContent='一共 '+g.length+' 盆，都是你自己记满的。再收一盆，就多一个品种。';
    }
  }
  function harvestState(){
    var b=book(), cs=cells(), st=bookStart(b), upto=b.size;
    if(st){
      var d=dayDiff(st,new Date())+1;
      upto=Math.min(b.size,Math.max(0,d));
    }
    if(upto<=0)return {b:b,full:false,real:0,need:Math.ceil(b.size/2),upto:0,left:b.size,done:false};
    var filled=0, real=0;
    for(var i=0;i<upto;i++){var c=cs[i];if(c){filled++;if(c.s==='ok'||c.s==='again')real++}}
    var need=Math.ceil(upto/2);
    return {b:b,full:filled>=upto,real:real,need:need,upto:upto,left:upto-filled,done:filled>=upto&&real>=need};
  }
  function renderHarvest(){
    var hv=document.getElementById('harvest');
    if(!hv)return;
    var h=harvestState();
    hv.style.display=h.b.harvested?'none':'block';
    hv.textContent=!h.full?('还差 '+h.left+' 天才到能收'):(h.done?'把这盆收进花房':'再做 '+(h.need-h.real)+' 道，才能收');
    hv.disabled=!h.done;
    hv.style.opacity=h.done?1:.5;
  }
  function applyTheme(){document.body.setAttribute('data-theme',data.theme)}
  function renderAll(){applyTheme();renderHead();renderBooks();renderMembers();renderGrid();try{hydrate()}catch(e){}renderPlant();renderGates();renderRank();renderMonth();renderGarden();if(window.JZV2&&window.JZV2.afterRender)window.JZV2.afterRender();if(window.JZPLUS&&window.JZPLUS.afterRender)window.JZPLUS.afterRender();}

  /* ---------- 抽屉 ---------- */
  function openSheet(i){
    cur=i;
    var b=book(), cs=cells(), c=cs[i];
    sheetTitle.textContent=isDate(b)?fmt(addDays(parseYmd(b.start),i)):('第 '+(i+1)+' 格');
    var hasPh=!!(c&&c.p), u=urls[photoKey(b,i)];
    document.getElementById('sheetHint').textContent='这一格，这次回看的结果是';
    var ecw=document.getElementById('ecWrap');if(ecw)ecw.hidden=true;
    shotBtn.textContent=hasPh?'📷 重拍一张':'📷 拍一张错题照片';
    delBtn.style.display=hasPh?'block':'none';
    if(hasPh&&u){sprev.classList.add('on');sprevImg.src=u}else{sprev.classList.remove('on');sprevImg.removeAttribute('src')}
    var opts=document.querySelectorAll('#mask .opt');
    for(var oi=0;oi<opts.length;oi++){opts[oi].classList.toggle('sel',!!(c&&c.s&&c.s===opts[oi].getAttribute('data-set')))}
    var vb=document.getElementById('viewBtn');
    var cc=document.getElementById('clearCell');
    if(cc)cc.style.display=(c&&(c.s||c.p))?'':'none';
    if(hasPh){
      if(!vb){vb=document.createElement('button');vb.id='viewBtn';vb.type='button';vb.textContent='🔍 看大图';
        vb.addEventListener('click',function(){openViewer(cur)});shotBtn.parentNode.insertBefore(vb,delBtn)}
    }else if(vb){vb.parentNode.removeChild(vb)}
    mask.classList.add('on');
  }
  function closeSheet(){mask.classList.remove('on')}
  function setStatus(s,e){
    var b=book(), cs=cells();
    var before=stageOf(seen(cs),b.size);
    if(!cs[cur])cs[cur]={s:null,p:false};
    var c0=cs[cur], prev=c0.s;
    c0.s=s;
    /* 又错：错因记下来；同一道题第二次以上又错，累加次数（同一状态重复点不算） */
    if(s==='again'){
      if(prev!=='again')c0.n=Math.min(9,(c0.n||0)+1);
      if(e)c0.e=e;
    }else if(e){c0.e=e}
    c0.t=ymd(new Date());
    save();closeSheet();renderAll();
    var after=stageOf(seen(cs),b.size);
    if(potBump)potBump(true);
    if(after>before)setTimeout(function(){toast('长到「'+STAGES[after].name+'」了')},1500);
  }
  function nudgeShot(){
    shotBtn.classList.remove('attn');
    void shotBtn.offsetWidth;
    shotBtn.classList.add('attn');
    setTimeout(function(){shotBtn.classList.remove('attn')},1800);
    try{shotBtn.scrollIntoView({block:'center',behavior:'smooth'})}catch(e){}
  }
  function tryStatus(s){
    var was=!!(cells()[cur]&&cells()[cur].s);
    /* 点「又错了」先问错在哪一步，选完才落记录 */
    if(s==='again'&&window.JZPLUS&&window.JZPLUS.showErrs){window.JZPLUS.showErrs(cur);return}
    setStatus(s);
    var c=cells()[cur];
    if(s==='none'){if(!was)toast('这天算没做，进度不加');return}
    if(!c||!c.p)toast('记下了 · 想留证据可以再贴张照片');
  }

  /* ---------- 照片 ---------- */
  shotBtn.addEventListener('click',function(){picker.click()});
  picker.addEventListener('change',function(e){
    var f=e.target.files&&e.target.files[0];if(!f)return;
    var b=book(), idx=cur, key=photoKey(b,idx);
    shrink(f,function(blob){
      dbPut(key,blob).then(function(ok){
        if(!ok){toast('这台手机的浏览器没让存照片，换一个浏览器再试');return}
        var cs=cells();
        if(!cs[idx])cs[idx]={s:null,p:false};
        cs[idx].p=true;
        if(urls[key])URL.revokeObjectURL(urls[key]);
        urls[key]=URL.createObjectURL(blob);
        if(pendingStatus){cs[idx].s=pendingStatus;pendingStatus=null;save();renderAll();hydrate();return}
        save();renderAll();hydrate();
      });
    });
    e.target.value='';
  });
  function shrink(file,cb){
    var img=new Image(), url=URL.createObjectURL(file);
    img.onload=function(){
      var max=820,w=img.width,h=img.height;
      if(w>max||h>max){var k=max/Math.max(w,h);w=Math.round(w*k);h=Math.round(h*k)}
      var cv=document.createElement('canvas');cv.width=w;cv.height=h;
      cv.getContext('2d').drawImage(img,0,0,w,h);
      URL.revokeObjectURL(url);
      cv.toBlob(function(bl){cb(bl||file)},'image/jpeg',0.78);
    };
    img.onerror=function(){URL.revokeObjectURL(url);cb(file)};
    img.src=url;
  }
  delBtn.addEventListener('click',function(){
    var b=book(), key=photoKey(b,cur), cs=cells();
    dbDel(key).then(function(){
      if(urls[key]){URL.revokeObjectURL(urls[key]);delete urls[key]}
      if(cs[cur])cs[cur].p=false;
      save();closeSheet();renderAll();
    });
  });

  /* 看图 */
  var vIndex=-1;
  function openViewer(i){
    var u=urls[photoKey(book(),i)];if(!u)return;
    vIndex=i;document.getElementById('viewerImg').src=u;document.getElementById('viewer').classList.add('on');
  }
  document.getElementById('viewerClose').addEventListener('click',function(){document.getElementById('viewer').classList.remove('on')});
  document.getElementById('viewerDel').addEventListener('click',function(){
    var b=book(), key=photoKey(b,vIndex), cs=cells();
    dbDel(key).then(function(){
      if(urls[key]){URL.revokeObjectURL(urls[key]);delete urls[key]}
      if(cs[vIndex])cs[vIndex].p=false;
      save();document.getElementById('viewer').classList.remove('on');renderAll();
    });
  });
  sprev.addEventListener('click',function(){openViewer(cur)});

  document.getElementById('closeSheet').addEventListener('click',closeSheet);
  mask.addEventListener('click',function(e){if(e.target===this)closeSheet()});
  Array.prototype.forEach.call(document.querySelectorAll('.opt'),function(el){
    el.addEventListener('click',function(){tryStatus(el.getAttribute('data-set'))});
  });
  document.getElementById('clearCell').addEventListener('click',function(){
    var b=book(), key=photoKey(b,cur), cs=cells(), c=cs[cur];
    var finish=function(){cs[cur]=null;save();closeSheet();renderAll();toast('这一格空了')};
    if(c&&c.p){dbDel(key).then(function(){if(urls[key]){URL.revokeObjectURL(urls[key]);delete urls[key]}finish()})}else finish();
  });

  /* ---------- 换肤 ---------- */
  function renderSkin(){
    themeRow.innerHTML='';styleRow.innerHTML='';
    THEMES.forEach(function(t){
      var d=document.createElement('div');d.className='thm'+(data.theme===t.id?' on':'');
      var dots=document.createElement('div');dots.className='dots';
      t.dots.forEach(function(c){var i=document.createElement('i');i.style.background=c;dots.appendChild(i)});
      var sp=document.createElement('span');sp.textContent=t.name;
      d.appendChild(dots);d.appendChild(sp);
      d.addEventListener('click',function(){data.theme=t.id;save();applyTheme();renderSkin()});
      themeRow.appendChild(d);
    });
    PLANTS.forEach(function(p){
      var d=document.createElement('div');d.className='sty'+(data.plant===p.id?' on':'');
      var im=document.createElement('img');im.src=p.thumb;im.alt='';
      var sp=document.createElement('span');sp.textContent=p.name;
      d.appendChild(im);d.appendChild(sp);
      d.addEventListener('click',function(){data.plant=p.id;save();renderPlant();renderSkin()});
      styleRow.appendChild(d);
    });
  }
  document.getElementById('skinBtn').addEventListener('click',function(){renderSkin();skinMask.classList.add('on')});
  document.getElementById('skinDone').addEventListener('click',function(){skinMask.classList.remove('on')});
  skinMask.addEventListener('click',function(e){if(e.target===this)this.classList.remove('on')});

  document.getElementById('renameSave').addEventListener('click',function(){
    var v=renameInput.value.trim();if(!v||!renaming)return;
    data.members.forEach(function(m){if(m.id===renaming)m.name=v});
    save();renameMask.classList.remove('on');renderAll();
  });
  document.getElementById('renameCancel').addEventListener('click',function(){renameMask.classList.remove('on')});
  renameMask.addEventListener('click',function(e){if(e.target===this)this.classList.remove('on')});

  /* ---------- 在线榜 ---------- */
  var LB=(function(){
    try{
      var cands=[];
      if(window.xhs){
        cands.push(window.xhs.rank,window.xhs.leaderboard);
        if(window.xhs.miniTool)cands.push(window.xhs.miniTool.rank,window.xhs.miniTool.leaderboard);
        if(window.xhs.mini)cands.push(window.xhs.mini.rank,window.xhs.mini.leaderboard);
      }
      for(var i=0;i<cands.length;i++){
        var o=cands[i];
        if(o&&typeof o.submitScore==='function'&&typeof o.getRankList==='function')return o;
      }
    }catch(e){}
    return null;
  })();
  var onlineOK=false, lbTimer=null, lbDemo=/lb=1/.test(location.search),
      lbDemoList=[{rank:1,score:92092,nickname:'东东妈妈',avatar:''},{rank:2,score:34034,nickname:'两只吞金兽',avatar:''},
                  {rank:3,score:12012,nickname:'三年级自救会',avatar:''},{rank:9,score:8008,nickname:'小雨妈妈',avatar:''}];

  function powerOf(){
    if(window.JZV2&&window.JZV2.power)return window.JZV2.power();
    var cs=cells(), n=seen(cs), ok=cs.filter(function(c){return c&&c.s==='ok'}).length;
    return n*1000+ok;
  }
  function weekKey(d){
    d=d||new Date();
    var t=new Date(d.getFullYear(),d.getMonth(),d.getDate());
    t.setDate(t.getDate()-((t.getDay()+6)%7));
    return t.getFullYear()+'-'+pad(t.getMonth()+1)+'-'+pad(t.getDate());
  }
  /* 榜分 = 本周新攒的花力；周一零点归零，老库存不进榜 */
  function myScore(){
    var p=powerOf(), wk=weekKey();
    if(!data.week||data.week.k!==wk||typeof data.week.base!=='number'){
      var gained=(data.harvestLog||[]).filter(function(x){return x&&x.d>=wk}).length;
      data.week={k:wk,base:Math.max(0,p-gained)};
      try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){}
    }
    return Math.max(0,p-(data.week.base||0));
  }
  /* 榜分编码：高三位=本周花力，低三位=总花力（用于称号与同分排序） */
  function encScore(){return Math.max(0,Math.min(999999,myScore()*1000+Math.min(999,powerOf())))}
  function decScore(v){v=Number(v)||0;if(v<0)v=0;return {week:Math.floor(v/1000),pw:v%1000}}
  function fmtScore(v){var d=decScore(v);return d.week+' 花力'}
  var lastSent=-1, lastSentAt=0, sendTimer=null;
  function submitScore(){
    if(!LB||!onlineOK)return;
    var sc=encScore();
    if(sc===lastSent)return;
    if(sendTimer)clearTimeout(sendTimer);
    var wait=lastSent<0?800:Math.max(800,30000-(Date.now()-lastSentAt));
    sendTimer=setTimeout(function(){
      var v=encScore();
      if(v===lastSent)return;
      lastSent=v;lastSentAt=Date.now();
      try{LB.submitScore({board:1,score:v})}catch(e){}
    },wait);
  }
  function nickFallback(n){return (n&&n.slice(0,1))||'?'}

  function renderOnline(){
    var box=rankRows, title=rankCard.querySelector('h2'), hint=rankCard.querySelector('.hint');
    var tp2=rankCard.querySelector('.tape');if(tp2)tp2.textContent='全站 · 谁最勤';
    title.textContent='花力榜 · 本周';
    hint.textContent='本周新攒的花力：盆 1、束 3、篮 9、架 27、园 81。合成不加分。';
    var footEl=rankCard.querySelector('.foot');if(footEl)footEl.style.display='none';
    function paint(list,my){
      box.innerHTML='';
      list.forEach(function(it,k){
        var dec=decScore(it.score), odd=dec.week>2000;
        var d=document.createElement('div');d.className='lbrow'+(my&&it.rank===my.rank?' me2':'')+(odd?' odd':'');
        d.setAttribute('data-pw',String(dec.pw));
        var rk=document.createElement('span');rk.className='rk';rk.textContent=odd?'—':it.rank;
        var av=document.createElement('span');av.className='av2';
        if(it.avatar){var im=document.createElement('img');im.src=it.avatar;im.alt='';
          im.onerror=function(){av.textContent=nickFallback(it.nickname);av.innerHTML='';av.textContent=nickFallback(it.nickname)};
          av.appendChild(im);}
        else av.textContent=nickFallback(it.nickname);
        var nm=document.createElement('span');nm.className='nm';nm.textContent=it.nickname||'匿名同学';
        var sc=document.createElement('span');sc.className='sc';sc.textContent=odd?'待核':fmtScore(it.score);
        d.appendChild(rk);d.appendChild(av);d.appendChild(nm);d.appendChild(sc);
        box.appendChild(d);
      });
      if(my){
        var d2=document.createElement('div');d2.className='lbrow me2';
        var dw=decScore(my.score==null?encScore():my.score);
        d2.setAttribute('data-pw',String(dw.pw));
        d2.innerHTML='<span class="rk">'+my.rank+'</span><span class="av2">我</span><span class="nm">我 · 第 '+my.rank+' 名</span><span class="sc">'+fmtScore(my.score==null?encScore():my.score)+'</span>';
        box.appendChild(d2);
      }
      var foot=document.createElement('p');foot.className='lbnote';
      foot.textContent='同分先交的在前；周一零点清零。分数由各人手机上报，仅供参考。头像和昵称由平台提供，不落盘。';
      box.appendChild(foot);
    }
    if(lbDemo){paint(lbDemoList,{rank:9,score:encScore()});return}
    LB.getRankList({board:1,period:'week'}).then(function(res){
      var list=(res&&res.list)||[];
      LB.getMyRank({board:1,period:'week'}).then(function(m){
        paint(list.slice(0,20),m||{rank:'—',score:encScore()});
      }).catch(function(){paint(list.slice(0,3),null)});
    }).catch(function(){onlineOK=false;rankCard.querySelector('h2').textContent='本机榜单';renderRank()});
  }

  /* ---------- 加人 ---------- */
  var pickColor=COLORS[0];
  function renderSwatches(){
    var box=document.getElementById('swatches');box.innerHTML='';
    COLORS.forEach(function(c){
      var b=document.createElement('button');b.className='sw2'+(c===pickColor?' on':'');b.type='button';b.style.background=c;
      b.addEventListener('click',function(){pickColor=c;renderSwatches()});
      box.appendChild(b);
    });
  }
  document.getElementById('memAdd').addEventListener('click',function(){
    var v=memName.value.trim();if(!v)return;
    data.members.push({id:uid('m'),name:v,color:pickColor});
    save();memMask.classList.remove('on');renderAll();
    toast('加上了「'+v+'」，点名字就能切过去');
  });
  document.getElementById('memCancel').addEventListener('click',function(){memMask.classList.remove('on')});
  memMask.addEventListener('click',function(e){if(e.target===this)this.classList.remove('on')});

  /* ---------- 新建本子 ---------- */
  function updNote(){
    if(!dStart.value||!dEnd.value){dNote.textContent='选好起止，自动铺满天数。';return}
    dNote.dataset.ok='';
    var a=parseYmd(dStart.value), b=parseYmd(dEnd.value);
    var days=dayDiff(a,b)+1;
    if(days<3){dNote.textContent='至少三天，不然一格都铺不满。';return}
    if(days>60){dNote.textContent='最长 60 天，现在选了 '+days+' 天，收窄一点。';return}
    dNote.textContent='';dNote.dataset.ok='1';
  }
  dStart.addEventListener('change',updNote);dEnd.addEventListener('change',updNote);
  document.getElementById('bookCancel').addEventListener('click',function(){bookMask.classList.remove('on')});
  bookMask.addEventListener('click',function(e){if(e.target===this)this.classList.remove('on')});
  document.getElementById('bookAdd').addEventListener('click',function(){
    var a=parseYmd(dStart.value||ymd(new Date())), b=parseYmd(dEnd.value||ymd(addDays(new Date(),20)));
    var days=dayDiff(a,b)+1;
    if(days<3){toast('至少三天');return}
    if(days>60){toast('最长 60 天，收窄一点');return}
    var nm=bookName.value.trim();
    if(!nm)nm=(a.getMonth()+1)+'月'+a.getDate()+'日–'+(b.getMonth()+1)+'月'+b.getDate()+'日';
    data.books.push({id:uid('b'),name:nm,type:'term',size:days,start:ymd(a),end:ymd(b),byMember:{}});
    data.activeBook=data.books[data.books.length-1].id;calYM=null;
    save();bookMask.classList.remove('on');renderAll();
  });

  /* ---------- 全屏成长 ---------- */
  function seeds(){
    var box=document.getElementById('seeds');box.innerHTML='';
    for(var i=0;i<14;i++){
      var d=document.createElement('i');
      d.style.left=(Math.random()*100)+'%';d.style.top='0';
      d.style.animationDelay=(Math.random()*4).toFixed(2)+'s';
      d.style.animationDuration=(3.6+Math.random()*1.6).toFixed(2)+'s';
      box.appendChild(d);
    }
  }
  var gIdx=0;
  function renderGrow(anim){
    var im=document.getElementById('gImg'), st=STAGES[gIdx];
    im.src=plantImg(gIdx);
    im.style.animation='none';void im.offsetWidth;
    im.style.animation='gpop .55s cubic-bezier(.2,1.35,.4,1)';
    document.getElementById('gName').textContent=st.name;
    document.getElementById('gSay').textContent=st.say;
    var dots=document.getElementById('gDots');dots.innerHTML='';
    STAGES.forEach(function(_,k){
      var i=document.createElement('i');if(k===gIdx)i.className='on';dots.appendChild(i);
    });
    document.getElementById('gPrev').disabled=gIdx===0;
    document.getElementById('gNext').disabled=gIdx===STAGES.length-1;
  }
  function showGrow(){
    var b=book(), n=seen(cells());
    gIdx=stageOf(n,b.size);
    renderGrow();
    seeds();
    grow.classList.add('on');document.body.style.overflow='hidden';
  }
  function growAt(k){
    gIdx=Math.max(0,Math.min(STAGES.length-1,Number(k)||0));
    renderGrow();seeds();
    grow.classList.add('on');document.body.style.overflow='hidden';
  }
  document.getElementById('gPrev').addEventListener('click',function(){if(gIdx>0){gIdx--;renderGrow()}});
  document.getElementById('gNext').addEventListener('click',function(){if(gIdx<STAGES.length-1){gIdx++;renderGrow()}});
  (function growSwipe(){
    var sx=0,sy=0,st=0;
    var el=document.getElementById('grow');
    el.addEventListener('touchstart',function(e){
      if(e.touches.length!==1)return;
      sx=e.touches[0].clientX;sy=e.touches[0].clientY;st=Date.now();
    },{passive:true});
    el.addEventListener('touchend',function(e){
      var t=e.changedTouches[0],dx=t.clientX-sx,dy=t.clientY-sy;
      if(Math.abs(dx)<40||Math.abs(dx)<Math.abs(dy)*1.4||Date.now()-st>900)return;
      if(dx<0&&gIdx<STAGES.length-1){gIdx++;renderGrow()}
      else if(dx>0&&gIdx>0){gIdx--;renderGrow()}
    },{passive:true});
  })();
  document.getElementById('gClose').addEventListener('click',function(){grow.classList.remove('on');document.body.style.overflow=''});
  document.getElementById('watchBtn').addEventListener('click',showGrow);

  (function mcardTap(){
    var row=document.querySelector('#monthCard .mrow');if(!row)return;
    row.addEventListener('click',function(){
      Array.prototype.forEach.call(row.querySelectorAll('em,b'),function(el){
        el.style.display='inline-block';el.style.animation='none';void el.offsetWidth;el.style.animation='numPop .4s cubic-bezier(.3,1.4,.4,1)';
      });
    });
  })();
  document.getElementById('harvest').addEventListener('click',function(){
    var b=book(), cs=cells(), h=harvestState();
    if(!h.full){toast('还有 '+h.left+' 天没记，记完再收');return}
    if(!h.done){toast('真回看过的 '+h.real+' 道，收盆要 '+h.need+' 道');return}
    if(b.harvested){toast('这盆已经收过了');return}
    var todayK=ymd(new Date());
    data.harvestLog=(data.harvestLog||[]).filter(function(x){return x&&x.d===todayK});
    if(data.harvestLog.length>=2){toast('今天已经收了 2 盆，明天再来');return}
    data.harvestLog.push({d:todayK});
    b.harvested=true;
    data.garden.push({pid:data.plant,name:b.name,date:ymd(new Date()),days:b.size,bid:b.id});
    save();renderAll();toast('收进花房了 · 第 '+data.garden.length+' 盆');
  });
  document.getElementById('reset').addEventListener('click',function(){
    var b=book();
    ensureMemberCells(b,me().id);b.byMember[me().id]=blankCells(b.size);
    save();renderAll();window.scrollTo({top:0,behavior:'smooth'});
  });

  /* ---------- 载入照片 ---------- */
  function hydrate(){
    var b=book(), cs=cells(), mid=me().id;
    cs.forEach(function(c,i){
      if(!c||!c.p)return;
      var key=b.id+'|'+mid+'|'+i;
      dbGet(key).then(function(blob){return blob?blob:dbGet(b.id+'|-|'+i)}).then(function(blob){
        if(!blob)return;
        if(urls[key])URL.revokeObjectURL(urls[key]);
        urls[key]=URL.createObjectURL(blob);
        var cellsEl=grid.querySelectorAll('.cell[data-i="'+i+'"]');
        for(var q=0;q<cellsEl.length;q++){
          var cell=cellsEl[q];
          if(cell.querySelector('.ph'))continue;
          var im=document.createElement('img');im.className='ph';im.alt='';im.src=urls[key];
          cell.insertBefore(im,cell.querySelector('.mark'));
          if(cell.className.indexOf('hasph')<0)cell.className+=' hasph';
        }
      });
    });
  }

  function fakeShot(i){
    var cv=document.createElement('canvas');cv.width=320;cv.height=280;
    var g=cv.getContext('2d');
    g.fillStyle='#EFE5CF';g.fillRect(0,0,320,280);
    g.strokeStyle='#D5DCCE';g.lineWidth=1.5;
    for(var y=34;y<280;y+=30){g.beginPath();g.moveTo(0,y);g.lineTo(320,y);g.stroke()}
    g.strokeStyle='#C9CFC2';g.beginPath();g.moveTo(26,0);g.lineTo(26,280);g.stroke();
    g.fillStyle='#3C463C';g.font='bold 16px sans-serif';
    g.fillText('3.  24 ÷ 6 + 8 =',48,62);
    g.fillStyle='#6E7A6A';g.font='15px sans-serif';
    g.fillText('= 4 + 8 = 12',76,96);
    g.strokeStyle='#B24B32';g.lineWidth=2.5;
    g.beginPath();g.moveTo(74,88);g.lineTo(188,88);g.stroke();
    g.fillStyle='#B24B32';g.font='bold 17px sans-serif';
    g.fillText('先乘除后加减',96,140);
    g.fillStyle='#7C8578';g.font='13px sans-serif';
    g.fillText('改：24÷6=4，4+8=12',76,176);
    g.fillStyle='rgba(216,201,166,.5)';g.fillRect(0,236,320,44);
    return cv.toDataURL('image/jpeg',0.7);
  }

  /* ---------- 禁双指缩放（WebView 兜底） ---------- */
  (function noZoom(){
    var stop=function(e){if(e.touches&&e.touches.length>1)e.preventDefault()};
    document.addEventListener('touchstart',stop,{passive:false});
    document.addEventListener('touchmove',stop,{passive:false});
    document.addEventListener('gesturestart',function(e){e.preventDefault()});
    document.addEventListener('gesturechange',function(e){e.preventDefault()});
    document.addEventListener('gestureend',function(e){e.preventDefault()});
    document.addEventListener('dblclick',function(e){e.preventDefault()});
  })();

  /* ---------- 启动 ---------- */
  var demoN=(function(){var m=/demo=(\d+)/.exec(location.search);return m?+m[1]:null})();
  var demoTerm=/term=1/.test(location.search);
  var demoGarden=/garden=(\d+)/.exec(location.search);
  load();
  (function themeParam(){
    var t=/theme=(pine|indigo|clay)/.exec(location.search);if(t)data.theme=t[1];
    var p=/plant=([a-z]+)/.exec(location.search);if(p)data.plant=p[1];
  })();
  renderSwatches();
  if(demoGarden&&data){var gn=+demoGarden[1],ids=['sunflower','tulip','clover','rose','bamboo','lily','tomato','lavender','monstera','osmanthus'];for(var gi=0;gi<gn;gi++)data.garden.push({pid:ids[gi%ids.length],name:'第 '+(gi+1)+' 盆',days:30});}
  if(/full=1/.test(location.search)){
    var bf=book(),cf=cells();for(var fi=0;fi<cf.length;fi++)cf[fi]={s:'ok'};
  }
  if(demoTerm){
    var t0=new Date();
    data.books.push({id:'bt',name:'寒假本',type:'term',size:21,start:ymd(t0),end:ymd(addDays(t0,20)),cells:blankCells(21)});
    data.activeBook='bt';
    var tb=book();
    for(var i=0;i<15;i++)tb.cells[i]={s:(i%6===2?'again':(i%8===4?'none':'ok')),p:(i%4===1)};
  }else if(demoN!==null){
    var b0=book(), m0=me(), cs0=ensureMemberCells(b0,m0.id);
    for(var j=0;j<Math.min(demoN,30);j++)cs0[j]={s:(j%7===3?'again':(j%9===5?'none':'ok')),p:(j%5===1)};
    if(data.members.length===1){
      var sib={id:'ms',name:'弟弟',color:COLORS[1]};
      data.members.push(sib);
      var sn=Math.max(4,Math.round(demoN*0.6)), csS=ensureMemberCells(b0,sib.id);
      for(var k=0;k<sn;k++)csS[k]={s:(k%6===2?'again':(k%8===4?'none':'ok')),p:false};
    }
  }
  renderAll();
  try{cloudBoot()}catch(e){}
  (function splash(){
    var sp=document.getElementById('splash');if(!sp)return;
    if(/nosplash=1/.test(location.search))return;
    var b=book(), n=seen(cells()), idx=stageOf(n,b.size), st=STAGES[idx];
    document.getElementById('spImg').src=plantImg(idx);
    document.getElementById('spName').textContent=st.name;
    document.getElementById('spSub').textContent=st.sub;
    var dots=document.getElementById('spDots');
    if(dots){dots.innerHTML='';for(var i=0;i<14;i++){(function(i){
      var e=document.createElement('i');
      var sz=3+Math.random()*4;
      e.style.width=sz+'px';e.style.height=sz+'px';
      e.style.left=(8+Math.random()*84)+'%';
      e.style.top=(52+Math.random()*40)+'%';
      e.style.background=['#E2A93B','#C9A063','#B7C39A','#E6C77A'][i%4];
      e.style.animationDelay=(Math.random()*2.2).toFixed(2)+'s';
      dots.appendChild(e);
    })(i)}}
    sp.classList.add('on');
    var t=setTimeout(close,2500);
    function close(){clearTimeout(t);sp.classList.add('out');
      setTimeout(function(){sp.classList.remove('on','out')},460)}
    sp.addEventListener('click',close);
  })();
  if(LB&&!lbDemo){
    LB.getRankList({board:1,period:'week'}).then(function(){onlineOK=true;renderRank()}).catch(function(){onlineOK=false;renderRank()});
  }

  openDB().then(function(){
    var b=book(), cs=cells(), mid=me().id;
    if(demoTerm||demoN!==null){
      var filled=cs.filter(function(c){return c&&c.p});
      cs.forEach(function(c,i){if(c&&c.p)urls[b.id+'|'+mid+'|'+i]=fakeShot(i)});
      renderGrid();
    }
    hydrate();
  });
  /* 全局按压反馈：涟漪 + 缩放 */
  (function(){
    var SEL='button,.cell,.book,.mem,.addbook,.addmem,.menu-item,.opt,.sty,.sw2,.watch,.sprev,.imgs';
    document.addEventListener('pointerdown',function(e){
      var t=e.target;if(!t||!t.closest)return;
      if(t.closest('input,textarea'))return;
      var el=t.closest(SEL);if(!el)return;
      var cs=getComputedStyle(el);
      if(cs.position==='static')el.style.position='relative';
      if(!el.classList.contains('imgs')&&cs.overflow!=='hidden')el.style.overflow='hidden';
      var r=el.getBoundingClientRect(),d=Math.max(r.width,r.height)*1.3;
      var s=document.createElement('span');s.className='rp';
      s.style.width=d+'px';s.style.height=d+'px';
      s.style.left=(e.clientX-r.left)+'px';s.style.top=(e.clientY-r.top)+'px';
      el.appendChild(s);
      setTimeout(function(){if(s.parentNode)s.parentNode.removeChild(s)},480);
      if(el.classList.contains('cell')){el.classList.remove('hit');void el.offsetWidth;el.classList.add('hit');
        setTimeout(function(){el.classList.remove('hit')},320);}
    },{passive:true});
  })();

  /* 点花盆：盆一定动，天气每次不一样 */
  var potBump=null;
  (function(){
    var wrap=document.getElementById('plantTap');if(!wrap)return;
    var img=document.getElementById('stageImg');
    var fx=document.createElement('div');fx.className='fx';wrap.appendChild(fx);
    var last=-1;
    function clear(){
      fx.innerHTML='';
      Array.prototype.forEach.call(wrap.querySelectorAll('.halo'),function(h){if(h.parentNode)h.parentNode.removeChild(h)});
    }
    function halo(){
      var h=document.createElement('span');h.className='halo';wrap.appendChild(h);
      setTimeout(function(){if(h.parentNode)h.parentNode.removeChild(h)},760);
    }
    function put(cls,style,delay){
      var e=document.createElement('i');e.className=cls;
      for(var k in style)e.style[k]=style[k];
      if(delay!==undefined)e.style.animationDelay=delay+'ms';
      fx.appendChild(e);
    }
    function paint(kind){
      clear();
      var i,ang,r;
      if(kind==='rain'){
        for(i=0;i<10;i++)put('drop',{left:(8+Math.random()*84)+'%',top:(Math.random()*10)+'%'},i*55);
      }else if(kind==='sun'){
        put('ray',{top:(16+Math.random()*20)+'%'});
        for(i=0;i<6;i++)put('star',{left:(18+Math.random()*64)+'%',top:(8+Math.random()*42)+'%','--dx':(Math.random()*22-11)+'px','--dy':(Math.random()*22-11)+'px'},i*45);
      }else if(kind==='star'){
        for(i=0;i<7;i++){
          ang=Math.random()*Math.PI*2;r=30+Math.random()*34;
          put('star',{left:'50%',top:'48%','--dx':(Math.cos(ang)*r).toFixed(1)+'px','--dy':(Math.sin(ang)*r-8).toFixed(1)+'px'},i*30);
        }
      }else if(kind==='dirt'){
        for(i=0;i<7;i++)put('dirt',{left:(26+Math.random()*48)+'%',top:(54+Math.random()*8)+'%',
          '--dx':(Math.random()*76-38).toFixed(0)+'px','--dy':(-26-Math.random()*44).toFixed(0)+'px'},i*55);
      }else if(kind==='petal'){
        for(i=0;i<8;i++)put('petal',{left:(18+Math.random()*64)+'%',top:'2%','--dx':(Math.random()*34-17)+'px'},i*80);
      }
      halo();
    }
    var COMBOS=[{fx:'rain',pot:'pulse'},{fx:'sun',pot:'sway'},{fx:'star',pot:'pulse'},
                {fx:'dirt',pot:'jump'},{fx:'star',pot:'shk'},{fx:'dirt',pot:'pulse'}];
    function strip(){
      ['shk','spr','sink','jump','sway','pulse','idle'].forEach(function(c){wrap.classList.remove(c)});
      void wrap.offsetWidth;
    }
    function idleBack(){setTimeout(function(){if(stageOf(seen(cells()),book().size)>0)wrap.classList.add('idle')},920)}
    function bump(justRecorded){
      var b=book(),n=seen(cells()),idx=stageOf(n,b.size),st=STAGES[idx];
      if(idx===0){
        if(n===0){
          img.src=plantImg(1);strip();wrap.classList.add('spr');paint('dirt');
          setTimeout(function(){
            wrap.classList.remove('spr');wrap.classList.add('sink');
            setTimeout(function(){wrap.classList.remove('sink');img.src=plantImg(0);},300);
          },680);
          toast('还没记第一格，记完它就冒头');
        }else{
          var need=Math.max(1,Math.ceil(STAGES[1].r*b.size)-n);
          strip();wrap.classList.add('pulse');paint('dirt');
          setTimeout(function(){wrap.classList.remove('pulse')},900);
          toast('再记 '+need+' 格，它就发芽');
        }
        return;
      }
      var i=(last+2+Math.floor(Math.random()*(COMBOS.length-1)))%COMBOS.length;
      if(i===last)i=(i+1)%COMBOS.length;
      last=i;
      var c=COMBOS[i];
      strip();paint(c.fx);wrap.classList.add(c.pot);
      setTimeout(function(){wrap.classList.remove(c.pot)},900);
      idleBack();
      toast(justRecorded?('第 '+n+' 天 · '+st.name):(st.name+' · '+st.sub));
    }
    potBump=bump;
    wrap.addEventListener('click',function(){bump(false)});
  })();

  /* 三个数字：点一下会滚回去再滚回来 */
  function rollNum(el,to){
    var from=parseInt(el.textContent,10)||0;
    if(from===to){el.textContent=from;return}
    el.textContent='0';
    var t0=performance.now(),dur=420;
    function step(t){
      var k=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-k,3);
      el.textContent=Math.round(to*e);
      if(k<1)requestAnimationFrame(step);else el.textContent=to;
    }
    requestAnimationFrame(step);
  }
  (function trio(){
    var ts=document.querySelectorAll('.trio .t');
    Array.prototype.forEach.call(ts,function(t,k){
      t.setAttribute('role','button');
      t.addEventListener('click',function(){
        var em=t.querySelector('em'),v=parseInt(em.dataset.v||em.textContent,10)||0;
        em.style.animation='none';void em.offsetWidth;
        em.style.animation='numPop .44s cubic-bezier(.3,1.4,.4,1)';
        rollNum(em,v);
        if(k===0)toast('这个月已经记了 '+v+' 天');
        else if(k===1)toast('重做对了 '+v+' 天，可以先放下');
        else toast('还有 '+v+' 天空着，空着也算数');
      });
    });
  })();

  /* 抽屉：小条能按能拖，点蒙层就关 */
  (function sheets(){
    Array.prototype.forEach.call(document.querySelectorAll('.sheet-mask'),function(mk){
      var sh=mk.querySelector('.sheet');if(!sh)return;
      var gp=sh.querySelector('.grip');
      if(!gp){gp=document.createElement('div');gp.className='grip';sh.insertBefore(gp,sh.firstChild)}
      function close(){mk.classList.remove('on')}
      var downOnMask=false;
      mk.addEventListener('pointerdown',function(e){downOnMask=(e.target===mk)});
      mk.addEventListener('click',function(e){if(e.target===mk&&downOnMask)close();downOnMask=false});
      gp.addEventListener('click',close);
      var sy=0,dy=0,on=false;
      gp.addEventListener('touchstart',function(e){
        sy=e.touches[0].clientY;dy=0;on=true;sh.style.transition='none';
      },{passive:true});
      gp.addEventListener('touchmove',function(e){
        if(!on)return;dy=e.touches[0].clientY-sy;
        if(dy>0)sh.style.transform='translateY('+dy+'px)';
      },{passive:true});
      gp.addEventListener('touchend',function(){
        if(!on)return;on=false;
        sh.style.transition='transform .22s ease';sh.style.transform='';
        if(dy>64)close();
        setTimeout(function(){sh.style.transition=''},240);
      });
    });
  })();

  /* 抽屉打开时，底下的页面不跟着滚 */
  (function lockBody(){
    var masks=document.querySelectorAll('.sheet-mask');
    function any(){var on=false;Array.prototype.forEach.call(masks,function(m){if(m.classList.contains('on'))on=true});return on}
    var ob=new MutationObserver(function(){var v=any()?'hidden':'';document.body.style.overflow=v;document.documentElement.style.overflow=v});
    Array.prototype.forEach.call(masks,function(m){ob.observe(m,{attributes:true,attributeFilter:['class']})});
  })();

  /* 按不动的按钮也要有回应：摇一下，并说清差在哪 */
  document.addEventListener('pointerdown',function(e){
    var b=e.target.closest&&e.target.closest('button[disabled],.hforgebtn.off');
    if(!b)return;
    b.classList.remove('nope');void b.offsetWidth;b.classList.add('nope');
    setTimeout(function(){b.classList.remove('nope')},430);
    if(b.id==='harvest')toast(b.textContent||'还没到收这盆的时候');
  },true);

  /* 不同按钮的不同手感 */
  document.addEventListener('click',function(e){
    var el=e.target.closest&&e.target.closest('.book,.mem,.addbook,.addmem,.mbtn,#reset,.watch,.skinbtn');
    if(!el)return;
    var spin=el.classList.contains('addbook')||el.classList.contains('addmem');
    el.classList.remove('tapk','tapk2');void el.offsetWidth;
    el.classList.add(spin?'tapk2':'tapk');
    setTimeout(function(){el.classList.remove('tapk','tapk2')},440);
  });

  /* 建本子的日期选择器 */
  var rp={y:0,m:0,start:null,end:null};
  var rpTitle=document.getElementById('rpTitle'), rpGrid=document.getElementById('rpGrid'),
      rpDays=document.getElementById('rpDays'), rpText=document.getElementById('rpText');
  function rpInit(){
    var t=new Date();rp.y=t.getFullYear();rp.m=t.getMonth();
  }
  function rpRender(){
    if(!rpTitle)return;
    rpTitle.textContent=rp.y+'年 '+(rp.m+1)+'月';
    rpGrid.innerHTML='';
    var lead=(new Date(rp.y,rp.m,1).getDay()+6)%7, dim=daysInMonth(rp.y,rp.m);
    var today=new Date();today.setHours(0,0,0,0);
    for(var p=0;p<lead;p++){var e=document.createElement('div');e.className='rday ph';rpGrid.appendChild(e)}
    for(var d=1;d<=dim;d++){(function(d){
      var dt=new Date(rp.y,rp.m,d), key=dt.getTime();
      var el=document.createElement('div');el.className='rday';el.textContent=d;
      var A=rp.start?rp.start.getTime():null, B=rp.end?rp.end.getTime():null;
      if(A&&key===A)el.classList.add('sel');
      if(B&&key===B)el.classList.add('sel');
      if(A&&B&&key>A&&key<B)el.classList.add('in');
      if(A&&B&&key===A)el.classList.add('in','st');
      if(A&&B&&key===B)el.classList.add('in','en');
      if(key===today.getTime())el.classList.add('td');
      el.addEventListener('click',function(){rpPick(dt)});
      rpGrid.appendChild(el);
    })(d)}
  }
  function rpSync(){
    var a=rp.start,b=rp.end;
    dStart.value=a?ymd(a):'';dEnd.value=b?ymd(b):'';
    if(!a){rpDays.textContent='0';rpText.textContent='点开始那天，再点结束那天';updNote();return}
    if(!b){rpDays.textContent='1';rpText.textContent=fmt(a)+' 开始，再点结束那天';updNote();return}
    var days=dayDiff(a,b)+1;
    rpDays.textContent=days;
    rpText.textContent=fmt(a)+' – '+fmt(b)+' · 一天一格';
    updNote();
  }
  function rpPick(dt){
    if(!rp.start||(rp.start&&rp.end)){rp.start=dt;rp.end=null}
    else if(dt.getTime()<rp.start.getTime()){rp.start=dt;rp.end=null}
    else rp.end=dt;
    rpRender();rpSync();
  }
  function rpSet(a,b){
    a=new Date(a.getFullYear(),a.getMonth(),a.getDate());
    b=new Date(b.getFullYear(),b.getMonth(),b.getDate());
    rp.start=a;rp.end=b;
    rp.y=a.getFullYear();rp.m=a.getMonth();
    rpRender();rpSync();
  }
  if(rpGrid){
    rpInit();rpRender();rpSync();
    document.getElementById('rpPrev').addEventListener('click',function(){
      var t=new Date(rp.y,rp.m-1,1);rp.y=t.getFullYear();rp.m=t.getMonth();rpRender();
    });
    document.getElementById('rpNext').addEventListener('click',function(){
      var t=new Date(rp.y,rp.m+1,1);rp.y=t.getFullYear();rp.m=t.getMonth();rpRender();
    });
    Array.prototype.forEach.call(document.querySelectorAll('.rchip'),function(ch){
      ch.addEventListener('click',function(){
        var now=new Date(),y=now.getFullYear(),m=now.getMonth(),p=ch.getAttribute('data-p');
        var a,b2;
        if(p==='winter'){
          if(m>=6)y++;
          a=new Date(y,0,20);b2=new Date(y,1,20);
        }else if(p==='summer'){
          if(m>=8)y++;
          a=new Date(y,6,1);b2=new Date(y,7,25);
        }else{
          a=new Date(y,m,now.getDate());b2=addDays(a,13);
        }
        rpSet(a,b2);
        Array.prototype.forEach.call(document.querySelectorAll('.rchip'),function(c){c.classList.remove('on')});
        ch.classList.add('on');
      });
    });
  }

  /* ---------- 云存档（云存储为内测能力，缺 API 或未授权时整体降级） ---------- */
  var CLOUD_COL='jz10-archive', cloudId='', cloudAt=0, cloudBusy=false, cloudTimer=null, cloudDead=false;
  function mt(){try{return (window.xhs&&window.xhs.miniTool)||null}catch(e){return null}}
  function cloudOK(){
    var m=mt();
    return !!(m&&typeof m.addCloudStorage==='function'&&typeof m.updateCloudStorage==='function'&&typeof m.queryCloudStorage==='function');
  }
  function packCells(cs){
    var a=[];
    (cs||[]).forEach(function(c,i){
      if(!c||!(c.s||c.p||c.e||c.n))return;
      var row=[i,c.s||'',c.p?1:0];
      if(c.e||c.n||c.t){row.push(c.e||'');row.push(c.n||0);row.push(c.t||'')}
      a.push(row);
    });
    return a;
  }
  function unpackCells(arr,n){
    var cs=blankCells(n);
    (Array.isArray(arr)?arr:[]).forEach(function(t,i){
      if(!t)return;
      if(!Array.isArray(t)){        /* 兼容直接存对象数组的旧档 */
        if(i<n&&(t.s||t.p||t.e||t.n))cs[i]=packCell(t);
        return;
      }
      if(t[0]>=0&&t[0]<n)cs[t[0]]=packCell({s:t[1],p:!!t[2],e:t[3],n:t[4],t:t[5]});
    });
    return cs;
  }
  function packCell(o){
    var c={s:o.s||null,p:!!o.p};
    if(o.e)c.e=o.e;
    if(o.n)c.n=Number(o.n)||0;
    if(o.t)c.t=o.t;
    return c;
  }
  function buildArchive(){
    var out={v:1,at:Date.now(),theme:data.theme,plant:data.plant,activeBook:data.activeBook,activeMember:data.activeMember,
      members:data.members,garden:data.garden||[],forge:data.forge||{bundle:0,basket:0,rack:0,garden:0},week:data.week||null,harvestLog:data.harvestLog||[],lastOpen:data.lastOpen||'',books:[]};
    data.books.forEach(function(b){
      var o={id:b.id,name:b.name,type:b.type,size:b.size,start:b.start,end:b.end||null,harvested:!!b.harvested,byMember:{}};
      for(var k in (b.byMember||{}))o.byMember[k]=packCells(b.byMember[k]);
      out.books.push(o);
    });
    return out;
  }
  function applyArchive(o){
    if(!o||!o.books||!o.books.length)return false;
    var bs=o.books.map(function(b){
      var nb={id:b.id,name:b.name||'本子',type:b.type||'month',size:b.size||30,start:b.start,end:b.end||null,harvested:!!b.harvested,byMember:{}};
      for(var k in (b.byMember||{}))nb.byMember[k]=unpackCells(b.byMember[k],nb.size);
      if(b.cells&&b.cells.length){var fk=(o.members&&o.members[0]&&o.members[0].id)||'m1';nb.byMember[fk]=unpackCells(b.cells,nb.size)}
      return nb;
    });
    data={theme:o.theme||'pine',plant:o.plant||'pot',activeBook:o.activeBook||bs[0].id,
      activeMember:o.activeMember||((o.members&&o.members[0]&&o.members[0].id)||'m1'),
      members:(o.members&&o.members.length)?o.members:[{id:'m1',name:'我家',color:COLORS[0]}],
      books:bs,garden:o.garden||[],forge:o.forge||{bundle:0,basket:0,rack:0,garden:0},week:o.week||null,harvestLog:o.harvestLog||[],lastOpen:o.lastOpen||'',cloudAt:o.at||0};
    if(!data.books.some(function(b){return b.id===data.activeBook}))data.activeBook=data.books[0].id;
    if(!data.members.some(function(m){return m.id===data.activeMember}))data.activeMember=data.members[0].id;
    calYM=null;
    try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){}
    return true;
  }
  function cloudBar(msg,label,act){
    var bar=document.getElementById('cloudBar');
    if(!bar){bar=document.createElement('div');bar.id='cloudBar';bar.className='cloudbar';document.body.appendChild(bar)}
    bar.dataset.armed='';
    bar.innerHTML='';
    var tx=document.createElement('span');tx.textContent=msg;
    var bt=document.createElement('button');bt.type='button';bt.textContent=label;
    bt.addEventListener('click',function(){
      if(bar.dataset.armed!=='1'){
        bar.dataset.armed='1';bt.textContent='再点一次就覆盖';
        setTimeout(function(){bar.dataset.armed='';bt.textContent=label},2600);
        return;
      }
      bar.dataset.armed='';bt.textContent=label;
      bar.classList.remove('on');
      try{act()}catch(e){}
    });
    var x=document.createElement('button');x.type='button';x.className='x';x.textContent='×';
    x.addEventListener('click',function(){bar.classList.remove('on')});
    bar.appendChild(tx);bar.appendChild(bt);bar.appendChild(x);
    setTimeout(function(){bar.classList.add('on')},40);
  }
  function cloudPush(){
    if(cloudDead||!cloudOK()||cloudTimer)return;
    cloudTimer=setTimeout(function(){
      cloudTimer=null;
      if(cloudBusy||!cloudOK())return;
      cloudBusy=true;
      var arc=buildArchive(), body='';
      try{body=JSON.stringify(arc)}catch(e){cloudBusy=false;return}
      if(body.length>60000){
        arc.garden=(arc.garden||[]).slice(-30);
        arc.books=arc.books.slice(-3);
        try{body=JSON.stringify(arc)}catch(e){cloudBusy=false;return}
      }
      if(body.length>64000){cloudBusy=false;return}
      var m=mt(), req;
      if(cloudId)req=m.updateCloudStorage({collection:CLOUD_COL,items:[{id:cloudId,content:arc}]});
      else req=m.addCloudStorage({collection:CLOUD_COL,items:[{content:arc}]});
      Promise.resolve(req).then(function(res){
        cloudBusy=false;
        var row=res&&res.data&&res.data[0];
        if(row&&row.id)cloudId=row.id;
        if(row&&row.status==='SUCCESS'){
          cloudAt=arc.at;data.cloudAt=arc.at;
          try{localStorage.setItem(KEY,JSON.stringify(data))}catch(e){}
        }
      }).catch(function(err){
        cloudBusy=false;
        var code=err&&(err.errCode||err.code);
        if(code===1006){cloudDead=true;return}
        if(code===1001||code===1004)cloudId='';
      });
    },45000);
  }
  function cloudBoot(){
    if(!cloudOK())return;
    var m=mt();
    Promise.resolve(m.queryCloudStorage({collection:CLOUD_COL,limit:1})).then(function(res){
      var items=(res&&res.items)||(res&&res.data&&res.data.items)||[];
      if(!items.length){cloudId='';cloudPush();return}
      cloudId=items[0].id;
      var c=items[0].content||{}, at=c.at||0, localAt=data.cloudAt||0;
      if(at>localAt+2000&&c.books&&c.books.length){
        cloudBar('云端有一份 '+fmt(new Date(at))+' 的进度','恢复',function(){
          if(applyArchive(c)){renderAll();toast('已恢复 · 照片要重新拍')}
        });
      }else{
        cloudPush();
      }
    }).catch(function(err){
      var code=err&&(err.errCode||err.code);
      if(code===1006)cloudDead=true;
    });
  }

  window.JZ={get data(){return data},set data(v){data=v},save:save,renderAll:renderAll,KEY:KEY,growAt:growAt,showGrow:showGrow,cloudBoot:cloudBoot,cloudOK:cloudOK,cloudPush:cloudPush,
    getCells:function(){return cells()},book:book,me:me,seen:seen,counts:counts,stageOf:stageOf,STAGES:STAGES,PLANTS:PLANTS,
    openSheet:openSheet,setStatus:setStatus,toast:toast,renderGrid:renderGrid,
    fmt:fmt,ymd:ymd,pad:pad,dayDiff:dayDiff,parseYmd:parseYmd,addDays:addDays,isDate:isDate,
    blankCells:blankCells,ensureMemberCells:ensureMemberCells,buildArchive:buildArchive,applyArchive:applyArchive};
})();
