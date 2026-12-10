/* Live scores for the bowl agates. Polls ESPN's public scoreboard from the reader's browser,
   matches each game by its two team names, and reports state/score back. Fails quietly. */
(function(){
var API='https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?limit=300&dates=';
var GROUPS=['80','81'];
function norm(s){return String(s).toLowerCase().replace(/&amp;/g,'&').replace(/\(\s*(ohio|oh)\s*\)/g,' oh ').replace(/\(\d+-\d+\)/g,'').replace(/#\d+\s*/g,'').replace(/\bst\.?(?=\s|$)/g,'state').replace(/[^a-z0-9& ]/g,' ').replace(/\s+/g,' ').trim()}
function split(m){return String(m).split(/\s+(?:vs\.|at)\s+/).map(norm)}
function ctToday(){var p={};new Intl.DateTimeFormat('en-CA',{timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value});return p.year+'-'+p.month+'-'+p.day}
function names(c){var t=c.team||{};return [t.location,t.shortDisplayName,t.displayName,t.abbreviation,t.name].filter(Boolean).map(norm)}
function hits(c,want){var n=names(c);if(n.indexOf(want)>=0)return 2;for(var i=0;i<n.length;i++)if(n[i].indexOf(want+' ')===0)return 1;return 0}
function matchEvent(item,evs){
  var w=split(item.m);if(w.length<2)return null;
  for(var i=0;i<evs.length;i++){
    var cs=(evs[i].competitions&&evs[i].competitions[0]&&evs[i].competitions[0].competitors)||[];if(cs.length!==2)continue;
    for(var k=0;k<2;k++){var a=cs[k],b=cs[1-k];
      if(hits(a,w[0])&&hits(b,w[1]))return {ev:evs[i],a:a,b:b}}}
  return null}
function result(mt){
  var st=mt.ev.status&&mt.ev.status.type||{};var r={state:st.state||'pre',detail:st.shortDetail||st.detail||''};
  if(r.state!=='pre'){var sa=+mt.a.score,sb=+mt.b.score;r.sc=[sa,sb];r.text=sa+'–'+sb;r.win=sa>sb?0:sb>sa?1:-1}
  return r}
var cache={},res={},timer=null;
function getDay(date){
  var d=date.replace(/-/g,'');
  return Promise.all(GROUPS.map(function(g){return fetch(API+d+'&groups='+g).then(function(r){return r.ok?r.json():{events:[]}}).catch(function(){return {events:[]}})}))
    .then(function(a){return a.reduce(function(o,j){return o.concat(j.events||[])},[])})}
function start(items,cb){
  function poll(){
    var today=ctToday(),dates={};
    items.forEach(function(it){if(it.date<=today)dates[it.date]=1});
    var todo=Object.keys(dates).filter(function(d){return !(cache[d]&&cache[d].done)});
    Promise.all(todo.map(function(d){return getDay(d).then(function(evs){
      var all=items.filter(function(it){return it.date===d}),got=0,fin=0;
      all.forEach(function(it){var m=matchEvent(it,evs);if(m){var r=result(m);res[it.key]=r;got++;if(r.state==='post')fin++}});
      cache[d]={done:d<today&&fin===all.length}})}))
    .then(function(){
      cb(res);
      var live=Object.keys(res).some(function(k){return res[k].state==='in'});
      var soon=items.some(function(it){return it.date===ctToday()});
      clearTimeout(timer);timer=setTimeout(function(){if(document.hidden){timer=setTimeout(poll,60000)}else poll()},live?30000:soon?120000:600000)})
    .catch(function(){clearTimeout(timer);timer=setTimeout(poll,300000)})}
  poll();
  document.addEventListener('visibilitychange',function(){if(!document.hidden)poll()})}
window.BowlLive={start:start,norm:norm};
})();
