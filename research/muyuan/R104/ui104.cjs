const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert');
const root=process.argv[2];
function openPage(file){
 let doc=fs.readFileSync(path.join(root,file),'utf8'),elements={};
 for(let m of doc.matchAll(/id="(\w+)"/g))elements[m[1]]={innerHTML:'',value:'',setAttribute(k,v){this[k]=v},getBoundingClientRect(){return {left:0,width:1100}}};
 elements.data.textContent=doc.split('id="data" type="application/json">')[1].split('</script>')[0];
 let context=vm.createContext({location:{hash:"#K7"},document:{getElementById:k=>elements[k]}})
 let code=doc.split('<script>')[1].split('</script>')[0]
 vm.runInContext(code,context)
 return [elements,s=>vm.runInContext(s,context),JSON.parse(elements.data.textContent)]
}
const valid=(e,k)=>assert(e[k].innerHTML.length&&!/NaN|undefined|Infinity|\bnull\b/.test(e[k].innerHTML),k)
const text=fs.readFileSync(path.join(root,'index.html'),'utf8')
let count=0,n=0,missing=0
for(let file of fs.readdirSync(path.join(root,'stocks')).filter(k=>k.endsWith('.html'))){
 assert(text.includes('stocks/'+file+'#K7'))
 const [e,ev,p]=openPage('stocks/'+file);
 n++;
 if(!p.valid){assert(e.result.innerHTML.includes('没有有效行情'));missing++;continue}
 assert(p.pool.startsWith('EXT') ? Object.keys(p.arms).length===8 : Object.keys(p.arms).length===16); for(const k of Object.keys(p.arms)){
  ev('show("'+k+'")')
  assert(e.rule.value===k)
  for(const field of ['top','entry','annual','risk','flow','periods','deals','compare','legs','stamp','graph','note'])valid(e,field)
  assert(e.top.innerHTML.includes((p.arms[k].m.net*100).toFixed(2)+'%'))
  if(k==='K7'||p.code==='002714'){
    e.view.onclick();e.graph.onpointermove({clientX:512});valid(e,'graph');valid(e,'stamp');e.graph.onpointerleave();e.view.onclick()
  }
  if(k==='Wait1'&&p.pool==='JUL31')assert(e.note.innerHTML.includes('380,661.72')&&e.entry.innerHTML.includes('2026-08-31'))
  count++
 }
}
console.log('UI checks',n,count,missing,'trace views verified');assert(n===283&&missing===7&&count===2392)
