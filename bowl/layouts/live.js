/* Live overlay for the static bowl layouts: finds each game's matchup in the page, appends the score, resolves "A/B winner". */
(function(){
var thumb=/thumb=/.test(location.search);
function z(){var w=Math.max(innerWidth,320);document.body.style.zoom=thumb?1:Math.max(.6,Math.min(2.2,w/1000))}
z();addEventListener('resize',z);
if(thumb){document.querySelectorAll('.nv').forEach(function(a){a.style.display='none'})}
fetch('/bowl/games.json').then(function(r){return r.json()}).then(function(G){
  var norm=BowlLive.norm;
  var T=G.map(function(g){return String(g.m).split(/\s+(?:vs\.|at)\s+/).map(norm)});
  var orig=new Map(),made=[];
  function hasBoth(el,a,b){var t=norm(el.textContent);return t.indexOf(a)>=0&&t.indexOf(b)>=0}
  function deepest(g,i){
    var a=T[i][0],b=T[i][1];if(!b)return [];var out=[];
    document.querySelectorAll('body *').forEach(function(el){
      if(el.tagName==='SCRIPT'||el.tagName==='STYLE'||el.classList.contains('lvr')||el.classList.contains('nv'))return;
      if(!hasBoth(el,a,b))return;
      for(var k=0;k<el.children.length;k++){if(el.children[k].classList&&!el.children[k].classList.contains('lvr')&&hasBoth(el.children[k],a,b))return}
      out.push(el)});
    return out}
  var targets=G.map(deepest);
  var IT=G.map(function(g,i){return {key:i,date:g.dt.slice(0,10),m:g.m}});
  var RES={};
  function nm(m){return String(m).replace(/\(\d+-\d+\)/g,'').replace(/#\d+\s/g,'').split(/\s+(?:vs\.|at)\s+/).map(function(x){return x.trim()})}
  function paint(){
    made.forEach(function(n){n.remove()});made=[];
    G.forEach(function(g,i){var r=RES[i];targets[i].forEach(function(el){el.classList.toggle('pastx',!!r&&r.state==='post');
      if(!r||r.state==='pre')return;var p=nm(g.m),sp=document.createElement('span');
      sp.className='lvr'+(r.state==='in'?' lv':'');
      sp.textContent=(r.state==='in'?'LIVE ':'Final: ')+p[0]+' '+r.sc[0]+', '+p[1]+' '+r.sc[1]+(r.state==='in'&&r.detail?' · '+r.detail:'');
      el.appendChild(sp);made.push(sp)})});
    // resolve "A/B winner" placeholders using finished first-round games
    var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),n,list=[];while(n=w.nextNode())list.push(n);
    list.forEach(function(n){
      if(!orig.has(n)&&/winner/.test(n.nodeValue))orig.set(n,n.nodeValue);
      var o=orig.get(n);if(!o)return;
      n.nodeValue=o.replace(/([A-Za-z.&' ()-]+?)\/([A-Za-z.&' ()-]+?) winner/g,function(all,a,b){
        var A=norm(a.trim()),B=norm(b.trim());
        for(var i=0;i<G.length;i++){var r=RES[i];if(r&&r.state==='post'&&r.win>=0&&T[i].indexOf(A)>=0&&T[i].indexOf(B)>=0)return nm(G[i].m)[r.win]}
        return all})})}
  if(!thumb)BowlLive.start(IT,function(r){RES=r;paint()});
}).catch(function(){});
})();
