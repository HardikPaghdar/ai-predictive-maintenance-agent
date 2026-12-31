const $ = id => document.getElementById(id);
let cfg, current;
const make=(tag,txt,cls)=>{const n=document.createElement(tag); if(txt!==undefined)n.textContent=txt; if(cls)n.className=cls; return n};
async function request(url, options={}) {
  const response=await fetch(url,{headers:{"Content-Type":"application/json"},...options});
  const payload=await response.json();
  if(!response.ok)throw Error(typeof payload.detail==="string"?payload.detail:JSON.stringify(payload.detail));
  return payload;
}
function populate() { for(const f of cfg.fields) $("field-"+f.name).value=cfg.sample[f.name]??""; $("error").textContent=""; }
function render(r) {
  current=r; $("output-status").textContent="COMPLETE"; $("output-status").classList.add("done");
  const body=make("div",undefined,"result-content"), top=make("div",undefined,"result-top");
  top.append(make("h3",r.title),make("span",r.status,"result-status"));body.append(top,make("p",r.summary,"summary"));
  const metrics=make("div",undefined,"metrics");
  r.metrics.forEach(([label,value])=>{const card=make("div",undefined,"metric");card.append(make("small",label),make("b",value));metrics.append(card)});body.append(metrics);
  const rows=make("div",undefined,"rows");r.rows.forEach(([label,value])=>{const line=make("div",undefined,"data-row");line.append(make("span",label),make("b",value));rows.append(line)});if(r.rows.length)body.append(rows);
  if(r.trends){
    const section=make("section",undefined,"chart-card");section.append(make("h4",r.trends.title),make("p","Hourly readings · dashed line is the synthetic baseline","chart-caption"));
    const svg=(tag,attrs)=>{const node=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));return node};
    for(const line of r.trends.series){
      const series=make("div",undefined,"series-card"),head=make("div",undefined,"series-head");head.append(make("b",line.label+" · baseline "+line.baseline+" "+line.unit),make("span",line.values.at(-1).toFixed(2)+" "+line.unit));series.append(head);
      const lo=Math.min(...line.values,line.baseline),hi=Math.max(...line.values,line.baseline),pad=Math.max((hi-lo)*.15,.04),min=lo-pad,max=hi+pad;
      const plot=svg("svg",{viewBox:"0 0 500 91",role:"img","aria-label":line.label+" hourly trend in "+line.unit,class:"line-chart"});
      const x=i=>8+484*i/(line.values.length-1), y=v=>8+60*(max-v)/(max-min);
      for(const v of [min,(min+max)/2,max])plot.append(svg("line",{x1:8,y1:y(v),x2:492,y2:y(v),stroke:"#e1e8f1","stroke-width":1}));
      const points=line.values.map((v,i)=>x(i)+","+y(v)).join(" ");
      plot.append(svg("polygon",{points:"8,68 "+points+" 492,68",fill:"var(--tint)"}),svg("line",{x1:8,y1:y(line.baseline),x2:492,y2:y(line.baseline),stroke:"#65778c","stroke-width":1.7,"stroke-dasharray":"5 5"}),svg("polyline",{points,fill:"none",stroke:"var(--accent)","stroke-width":3,"stroke-linejoin":"round","stroke-linecap":"round"}));
      line.values.forEach((v,i)=>{const c=svg("circle",{cx:x(i),cy:y(v),r:2.8,fill:"var(--accent)"});const title=svg("title",{});title.textContent="Hour "+(i+1)+": "+v+" "+line.unit;c.append(title);plot.append(c)});
      const a=svg("text",{x:8,y:86,class:"axis-label"});a.textContent="Hour 1 · "+lo.toFixed(1)+"–"+hi.toFixed(1)+" "+line.unit;
      const b=svg("text",{x:492,y:86,"text-anchor":"end",class:"axis-label"});b.textContent="Hour "+line.values.length;plot.append(a,b);series.append(plot);section.append(series);
    }
    body.append(section);
  }
  if(r.bars){
    const section=make("section",undefined,"chart-card");section.append(make("h4",r.bars.title),make("p","Number of fictional accounts in each model risk tier","chart-caption"));
    const max=Math.max(1,...r.bars.items.map(x=>x.value));
    for(const item of r.bars.items){const row=make("div",undefined,"risk-bar-row");row.append(make("b",item.label));const track=make("div",undefined,"risk-track"),bar=make("div",undefined,"risk-fill "+item.label.toLowerCase());bar.style.width=(item.value/max*100)+"%";track.append(bar);row.append(track,make("span",String(item.value)));section.append(row)}
    body.append(section);
  }
  if(r.table){
    const table=r.table,card=make("section",undefined,"table-card"),scroll=make("div",undefined,"table-scroll"),t=make("table"),head=make("thead"),tr=make("tr");
    card.append(make("h4",table.title));table.headers.forEach(h=>tr.append(make("th",h)));head.append(tr);t.append(head);
    const tbody=make("tbody");table.rows.forEach(row=>{const line=make("tr");row.forEach(cell=>{const td=make("td",cell);if(["High","Moderate","Low"].includes(cell)){td.replaceChildren(make("span",cell,"risk-chip "+cell.toLowerCase()))}line.append(td)});tbody.append(line)});
    t.append(tbody);scroll.append(t);card.append(scroll);body.append(card);
  }
  if(r.drivers || r.accounts){
    const section=make("section",undefined,"chart-card");section.append(make("h4","Model contributions"),make("p","Signed contributions to the model log-odds relative to the training mean. Not causal explanations.","chart-caption"));
    const datasets=r.drivers?[{label:"Asset risk",drivers:r.drivers}]:r.accounts.map(a=>({label:a.id,drivers:a.drivers}));
    datasets.forEach((set,i)=>{const detail=make("details",undefined,"driver-detail");detail.open=i===0;detail.append(make("summary",set.label));const max=Math.max(0.1,...set.drivers.map(x=>Math.abs(x.contribution)));set.drivers.forEach(d=>{const row=make("div",undefined,"driver-row");row.append(make("span",d.label));const track=make("div",undefined,"driver-track"),bar=make("div",undefined,d.contribution>=0?"driver-pos":"driver-neg");bar.style.width=(Math.abs(d.contribution)/max*50)+"%";track.append(bar);row.append(track,make("b",(d.contribution>0?"+":"")+d.contribution.toFixed(2)));detail.append(row)});section.append(detail)});body.append(section);
  }
  if(r.tasks?.length){
    const tasks=make("section",undefined,"task-card");tasks.append(make("h4","Review checklist"));
    r.tasks.forEach(t=>{const line=make("div",undefined,"task-row");const left=make("div");left.append(make("b",t.title),make("small",t.owner));line.append(left,make("span",t.state,"task-status"));tasks.append(line)});body.append(tasks);
  }
  const trace=make("div",undefined,"trace");trace.append(make("strong","DECISION TRACE"),make("p",r.stages.join(" → ")),make("p",["forecast","method"].includes(r.model.kind)?"Model: "+r.model.label.replaceAll("_"," ")+" · "+r.model.detail:"Local intent model: "+r.model.label.replaceAll("_"," ")+" · score "+Math.round(r.model.confidence*100)+"% (not calibrated)"));body.append(trace);
  const actions=make("div",undefined,"actions");
  r.actions.forEach(a=>{const button=make("button",a,"action");button.onclick=async()=>{button.disabled=true;try{render(await request("/api/runs/"+r.id+"/action",{method:"POST",body:JSON.stringify({action:a})}));await history()}catch(e){$("error").textContent=e.message}finally{button.disabled=false}};actions.append(button)});
  const link=make("a","Export run JSON","secondary download");link.href="/api/runs/"+r.id+"/download";actions.append(link);
  body.append(actions);$("result").replaceChildren(body);
}
async function history(){const runs=await request("/api/runs");const container=$("records");container.replaceChildren();if(!runs.length){container.append(make("div","No runs yet. Start with the sample workflow.","no-records"));return}const list=make("div",undefined,"records");runs.forEach(r=>{const b=make("button",undefined,"record");b.append(make("b",r.id),make("span",r.status),make("span",new Date(r.created).toLocaleString()));b.onclick=()=>{render(r);$("result").scrollIntoView({behavior:"smooth",block:"nearest"})};list.append(b)});container.append(list)}
async function init(){
  try{
  cfg=await request("/api/config");document.title=cfg.title;document.documentElement.style.setProperty("--accent",cfg.accent);document.documentElement.style.setProperty("--tint",cfg.tint);
  [["brand-icon",cfg.icon],["brand-name",cfg.brand],["breadcrumb",cfg.brand],["eyebrow",cfg.industry],["title",cfg.title],["description",cfg.description],["form-title",cfg.form_title],["form-subtitle",cfg.form_subtitle]].forEach(([id,value])=>$(id).textContent=value);
  cfg.steps.forEach(([name,description],i)=>{const step=make("div",undefined,"step"),text=make("div");text.append(make("b",name),make("small",description));step.append(make("div",String(i+1).padStart(2,"0"),"step-num"),text);$("flow").append(step)});
  cfg.fields.forEach(f=>{const wrapper=make("div",undefined,"field"),label=make("label",f.label);label.htmlFor="field-"+f.name;let input;
  if(f.options){input=make("select");f.options.forEach(op=>{const n=make("option",op);n.value=op;input.append(n)})}else if(f.type==="textarea"){input=make("textarea");input.rows=f.rows||2}else{input=make("input");input.type=f.type||"text";if(f.type==="number"){input.min=f.min;input.max=f.max;input.step=1}}
  input.id=label.htmlFor;input.name=f.name;input.required=!f.optional;if(f.placeholder)input.placeholder=f.placeholder;wrapper.append(label,input);$("fields").append(wrapper)});
  populate();$("sample").onclick=populate;$("refresh").onclick=()=>history().catch(e=>$("error").textContent=e.message);
  $("form").onsubmit=async e=>{e.preventDefault();$("error").textContent="";$("run").disabled=true;try{const data=Object.fromEntries(new FormData(e.target));render(await request("/api/runs",{method:"POST",body:JSON.stringify(data)}));await history()}catch(error){$("error").textContent=error.message}finally{$("run").disabled=false}};
  await history();
  }catch(e){$("error").textContent=e.message}
}
init();
