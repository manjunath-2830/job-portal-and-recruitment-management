const $=s=>document.querySelector(s)
const view=$('#view'), modal=$('dialog'), form=$('#action')
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(label,action,primary=false)=>`<button type="button" class="${primary?'primary':''}" onclick="${action}">${label}</button>`
const tag=x=>`<span class="tag ${x}">${x}</span>`
const options=arr=>arr.map(x=>`<option>${esc(x)}</option>`).join('')
const modes=['Remote','Hybrid','On-site']
const stages=['Applied','Shortlisted','Interview','Hired','Rejected']
let user,jobs,records,users,tab='Jobs'
async function api(path,body){
  const response=await fetch('/api/'+path,body?{method:'POST',headers:{'X-Hire':'1'},body}: {cache:'no-store'})
  const result=await response.json()
  if(!response.ok)throw Error(result.error)
  return result
}
window.onunhandledrejection=e=>{e.preventDefault();alert(e.reason.message)}
async function send(path,body=new FormData()){
  await api(path,body)
  modal.close()
  await refresh()
}
function auth(register=false){
  $('#account').textContent='JBAS  /  TEAM 03'
  view.innerHTML=`<section class="welcome"><div class="hero"><small>Recruitment portal</small>
  <h1>Find your role.<br><b>Build your team.</b></h1><p>Explore openings, follow applications and manage interviews in one place.</p></div>
  <div class="card"><h2>${register?'Create an account':'Welcome back'}</h2>
  <form id="login">${register?'<label>Full name<input name="name" required maxlength="100"></label><label>Account type<select name="role"><option value="candidate">Job seeker</option><option value="recruiter">Recruiter</option></select></label>':''}
  <label>Email<input name="email" type="email" required></label><label>Password<input type="password" name="password" minlength="8" maxlength="128" required placeholder="At least 8 characters"></label>
  <button class="primary">${register?'Register':'Sign in'}</button> ${btn(register?'Back to sign in':'Create account','auth('+!register+')')}</form>
  <div class="line"><small>Explore demo accounts</small><nav>${['Candidate','Recruiter','Admin'].map((r,i)=>btn(r,'demo('+i+')')).join('')}</nav></div></div></section>`
  $('#login').onsubmit=e=>{e.preventDefault();send(register?'register':'login',new FormData(e.target))}
}
function demo(i){
  const data=new FormData()
  data.set('email',['candidate','recruiter','admin'][i]+'@demo.test')
  data.set('password','Team3Demo!')
  send('login',data)
}
async function refresh(){
  const data=await api('data')
  ;({user,jobs,records,users}=data)
  if(!user){tab='Jobs';auth();return}
  $('#account').innerHTML=esc(user.name)+btn('Sign out',"send('logout')")
  draw(tab)
}
function draw(page){
  tab=page
  const tabs=['Jobs','Applications','Reports']
  if(user.role==='admin')tabs.push('Users')
  const metrics=[['Open jobs',jobs.filter(j=>j.active).length],['Applications',records.length],['Interviews',records.filter(r=>r.status==='Interview').length]]
  view.innerHTML=`<div class="row"><div><small>${user.role} workspace</small><h1>${page==='Jobs'?'Job board':page}</h1></div>
  <div>${btn('Refresh','refresh()')} ${user.role==='recruiter'?btn('+ Post job','jobForm()',true):''}</div></div>
  <div class="stats">${metrics.map(([name,n])=>`<div class="card">${name}<b>${n}</b></div>`).join('')}</div>
  <nav>${tabs.map(x=>btn(x,"draw('"+x+"')",x===page)).join('')}</nav><section id="content"></section>`
  const c=$('#content')
  if(page==='Jobs'||page==='Applications'){
    c.innerHTML=`<nav><input class="wide" id="q" placeholder="Search by title, company, city or applicant" aria-label="Search">
    <select id="filter" aria-label="Filter">${options(page==='Jobs'?['All modes',...modes]:['All stages',...stages])}</select></nav><div class="grid" id="cards"></div>`
    $('#q').oninput=$('#filter').onchange=list
    list()
  }else if(page==='Users'){
    c.innerHTML='<article class="card"><h2>Registered users · '+users.length+'</h2>'+users.map(u=>`<div class="line row"><div>${esc(u.name)} · ${esc(u.email)}</div>${tag(u.role)}</div>`).join('')+'</article>'
  }else{
    c.innerHTML=`<article class="card"><div class="row"><h2>Application breakdown</h2>${btn('Export CSV','downloadReport()')}</div>
    <p>Current stage of each application, including closed jobs.</p>${stages.map(stage=>{
      const n=records.filter(a=>a.status===stage).length
      return `<div class="row">${stage}<b>${n}</b></div><div class="bar"><div style="width:${100*n/(records.length||1)}%"></div></div>`
    }).join('')}</article>`
  }
}
function list(){
  const q=$('#q').value.trim().toLowerCase(), f=$('#filter')
  const items=(tab==='Jobs'?jobs:records).filter(x=>[x.title,x.city,x.company,x.description,x.name,x.email].join(' ').toLowerCase().includes(q)&&(!f.selectedIndex||(x.mode||x.status)===f.value))
  $('#cards').innerHTML=items.map(tab==='Jobs'?jobCard:recordCard).join('')||'<p>No matches. Try changing the filters.</p>'
}
function jobCard(j){
  const applied=records.some(r=>r.job===j.id)
  let actions=user.role==='candidate'?(applied?tag('Applied'):btn('Apply now','applyForm('+j.id+')',true)):
    (user.role==='recruiter'?btn('Edit','jobForm('+j.id+')'):'')+btn(j.active?'Close job':'Reopen job',"send('toggle/"+j.id+"')")
  return `<article class="card"><div class="row"><small>${esc(j.company)}</small>${tag(j.active?'Open':'Closed')}</div>
    <h2>${esc(j.title)}</h2><div class="meta">${esc(j.city)} · ${j.mode}</div><p class="text">${esc(j.description)}</p><nav>${actions}</nav></article>`
}
function recordCard(r){
  return `<article class="card"><div class="row">${tag(r.status)}<span class="meta">${r.submitted}</span></div>
    <h2>${esc(r.title)}</h2>${esc(r.company)}<div class="line">${esc(r.name)} · ${esc(r.email)}</div>
    <p class="text">${esc(r.note)}</p>${r.slot?`<p><b>${esc(r.slot.replace('T',' '))} IST</b><br>${esc(r.venue)}</p>`:''}
    <nav>${user.role!=='admin'?`<a href="/api/resume/${r.id}">Download résumé</a>`:''}
    ${user.role==='recruiter'?btn('Review','review('+r.id+')',true):''}</nav></article>`
}
function openForm(title,fields,path){
  form.innerHTML='<h2>'+title+'</h2>'+fields+'<button class="primary">Save</button> '+btn('Cancel','modal.close()')
  form.onsubmit=e=>{e.preventDefault();send(path,new FormData(form))}
  modal.showModal()
}
function jobForm(id){
  openForm(id?'Edit job':'Post job', ['title','company','city'].map(k=>`<label>${k[0].toUpperCase()+k.slice(1)}<input name="${k}" maxlength="100" required></label>`).join('')+
    `<label>Work mode<select name="mode">${options(modes)}</select></label><label>Description<textarea name="description" maxlength="3000" required></textarea></label>`,
    id?'jobs/'+id:'jobs')
  if(id){
    const j=jobs.find(j=>j.id===id)
    for(const el of form.elements)if(el.name)el.value=j[el.name]
  }
}
function applyForm(id){
  openForm('Apply for '+esc(jobs.find(j=>j.id===id).title),`<label>Résumé · PDF up to 2 MiB<input name="resume" type="file" accept=".pdf" required></label>
    <label>Cover note (optional)<textarea name="note" maxlength="600"></textarea></label>`,'apply/'+id)
}
function review(id){
  const r=records.find(x=>x.id===id)
  openForm('Review '+esc(r.name),`<label>Decision<select name="status">${options(stages.slice(1))}</select></label>
    <div id="interview"><label>Date and time (IST)<input name="slot" type="datetime-local"></label><label>Venue or meeting link<input name="venue" maxlength="250"></label></div>
    <p>Saving replaces the previous decision and interview details.</p>`,'status/'+id)
  const {status,slot,venue}=form.elements
  if(r.status!=='Applied')status.value=r.status
  slot.value=r.slot
  venue.value=r.venue
  status.onchange=()=>{
    $('#interview').hidden=status.value!=='Interview'
    slot.required=venue.required=!$('#interview').hidden
  }
  status.onchange()
}
function downloadReport(){
  const quote=s=>'"'+String(s).replace(/^\s*[=+@-]/,"'$&").replaceAll('"','""')+'"'
  const rows=records.map(r=>[r.title,r.company,r.name,r.email,r.submitted,r.status,r.slot].map(quote).join(','))
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\ufeffRole,Company,Applicant,Email,Applied,Stage,Interview IST\r\n'+rows.join('\r\n')],{type:'text/csv'}))
  a.download='applications.csv'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
refresh()
