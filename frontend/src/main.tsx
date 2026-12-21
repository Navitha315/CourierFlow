import {createRoot} from 'react-dom/client'
import {useState, useEffect} from 'react'
import './style.css'

type Option = {id:number, name:string}
type Report = {today:number, month:number, rows:{day:string,name:string,paise:number}[]}
const money = (n:number) => (n/100).toLocaleString('en-IN',{style:'currency',currency:'INR'})
const today = new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Kolkata'}).format(new Date())

function App(){
  const [options,setOptions] = useState<{employees:Option[],categories:Option[]}>()
  const [employee,setEmployee] = useState('')
  const [day,setDay] = useState(today)
  const [report,setReport] = useState<Report>()
  const [version,reload] = useState(0)
  const [note,say] = useState('')
  const [busy,lock] = useState(false)
  const [lang,language] = useState('ta-IN')
  const [values,set] = useState<Record<string,string>>({})
  const url = '/api/report?employee_id='+employee+'&day='+day
  useEffect(()=>{
    fetch('/api/options').then(r=>r.json()).then(data=>{
      setOptions(data)
      setEmployee(String(data.employees[0].id))
    }).catch(()=>say('Could not load staff. Refresh to retry.'))
  },[])
  useEffect(()=>{
    let live=true
    setReport(undefined)
    if(employee && day) fetch(url).then(r=>{
      if(!r.ok) throw Error()
      return r.json()
    }).then(data=>{if(live)setReport(data)}).catch(()=>{if(live)say('Report unavailable. Refresh to retry.')})
    return ()=>{live=false}
  },[url,version])

  function listen(){
    const Speech=(window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    if(!Speech) return say('Voice unavailable here. Type the amounts below.')
    const mic=new Speech()
    mic.lang=lang
    mic.onerror=()=>say('No speech received. Check microphone access or type below.')
    mic.onend=()=>lock(false)
    mic.onresult=(event:any)=>{
      const words=event.results[0][0].transcript as string
      const updated={...values}
      let count=0
      for(const match of words.matchAll(/(extra petrol|petrol|lunch|other|பெட்ரோல்|மதிய உணவு|லஞ்ச்)\s*₹?\s*(\d+(?:\.\d+)?)/gi)){
        const key=match[1].toLowerCase()
        const label=key==='பெட்ரோல்'?'petrol':['மதிய உணவு','லஞ்ச்'].includes(key)?'lunch':key
        const category=options?.categories.find(c=>c.name.toLowerCase()===label)
        if(category){updated[category.id]=match[2];count++}
      }
      set(updated)
      say('Heard “'+words+'”. '+count+' matches. Check all amounts before saving.')
    }
    try{mic.start();lock(true);say('Listening…')}catch{mic.onerror()}
  }

  const items=(options?.categories||[]).filter(c=>Number(values[c.id])>0)
    .map(c=>({category_id:c.id,paise:Math.round(Number(values[c.id])*100)}))
  const total=items.reduce((a,b)=>a+b.paise,0)
  function reset(){set({});say('')}
  const fields=[['distance_km','Distance (km)'],['taken','Covers taken'],['delivered','Delivered']]
  return <main>
    <header><strong>↗ CourierFlow</strong><span>Branch demo · IST</span></header>
    <h1>Daily expenses</h1>
    <div className="grid">
    <form key={employee+day} onSubmit={async e=>{
      e.preventDefault()
      const form=e.currentTarget
      const data=Object.fromEntries(new FormData(form))
      if(Number(data.delivered)>Number(data.taken)) return say('Delivered exceeds covers taken.')
      if(!items.length)return say('Enter at least one expense.')
      if(!confirm('Save '+money(total)+' for '+options?.employees.find(x=>String(x.id)===employee)?.name+' on '+day+'?'))return
      lock(true)
      try{
        const r=await fetch('/api/logs',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({...data,employee_id:Number(employee),day,items})})
        if(!r.ok)return say(r.status===409?'Check for an existing entry for this date.':'Check the figures and retry.')
        const result=await r.json()
        fields.forEach(([key])=>{(form.elements.namedItem(key) as HTMLInputElement).value=""});set({});say('Saved. '+result.pending+' covers pending.')
        reload(n=>n+1)
      }catch{say('Connection interrupted. Check the report before retrying.')}
      finally{lock(false)}
    }}>
    <fieldset disabled={busy}>
      <div className="row"><label>Employee<select value={employee} onChange={e=>{reset();setEmployee(e.target.value)}}>
        {options?.employees.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
      <label>Date<input required type="date" value={day} onChange={e=>{reset();setDay(e.target.value)}}/></label></div>
      <h2>Delivery run</h2>
      <div className="row">{fields.map(([key,label])=><label key={key}>{label}
        <input required type="number" min="0" name={key} step={key==='distance_km'?'.01':'1'}/></label>)}</div>
      <h2>Expenses in ₹</h2>
      <div className="row"><select aria-label="Speech language" value={lang} onChange={e=>language(e.target.value)}>
        <option value="ta-IN">தமிழ்</option><option value="en-IN">English</option></select>
        <button type="button" className="voice" onClick={listen}>Speak amounts</button></div>
      <p>Try “Petrol 200, lunch 100”. Speech may use an external browser service. Use demo data only.</p>
      <div className="amounts">{options?.categories.map(c=><label key={c.id}>{c.name}
        <input type="number" min="0" step=".01" placeholder="0" value={values[c.id]||''} onChange={e=>set({...values,[c.id]:e.target.value})}/></label>)}</div>
      <button disabled={!employee}>Review &amp; save · {money(total)}</button>
    </fieldset><div role="status">{note}</div></form>
    <aside><h2>Monthly report</h2>
      <p>{day.slice(0,7)} · Selected employee</p>
      {report && <><b>{money(report.month)}</b>
      <p>Selected day · {money(report.today)}</p>
      <a href={url+'&excel=true'}>Download Excel ↓</a>
      {!report.rows.length && <p>No entries this month.</p>}
      {report.rows.map((r,i)=><section key={i}><span>{r.day.slice(5)} · {r.name}</span>{money(r.paise)}</section>)}</>}
    </aside></div></main>
}
createRoot(document.getElementById('root')!).render(<App/>)
