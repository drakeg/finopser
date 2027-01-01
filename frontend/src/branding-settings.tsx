import React, {useState} from 'react'
import {branding, defaults, empty, type Brand} from './branding'

export function Attribution(){return <footer className="product-attribution"><a href="https://github.com/drakeg/finopser/blob/main/LICENSE" target="_blank" rel="noreferrer">MIT License</a> · Mad Mallard Solutions</footer>}

function BrandForm({scope,initial,base}:{scope:'deployment'|'organization';initial:Brand;base:Brand}){
 const[values,setValues]=useState(initial)
 const[busy,setBusy]=useState(false)
 const[error,setError]=useState('')
 const set=(key:keyof Brand,value:string)=>setValues(current=>({...current,[key]:value}))
 const preview={display_name:values.display_name.trim()||base.display_name,tagline:values.tagline.trim()||base.tagline,accent_color:/^#[0-9a-fA-F]{6}$/.test(values.accent_color)?values.accent_color:base.accent_color}
 const save=async(event:React.FormEvent)=>{
   event.preventDefault();setError('');setBusy(true)
   try{
     const csrf=document.cookie.split('; ').find(c=>c.startsWith('csrftoken='))?.split('=')[1]??''
     const response=await fetch('/api/branding/'+scope+'/',{method:'PUT',credentials:'include',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(values)})
     if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail??'Unable to save branding.')}
     window.location.reload()
   }catch(err){setError(err instanceof Error?err.message:'Unable to save branding.');setBusy(false)}
 }
 return <form className="branding-form" onSubmit={save}>
   <h3>{scope==='deployment'?'Deployment branding':'Workspace branding'}</h3>
   <p>{scope==='deployment'?'Applies to public pages and workspaces without overrides.':'Applies only to signed-in members of this workspace.'} Leave a field blank to inherit its default.</p>
   <label>Display name<input maxLength={80} value={values.display_name} onChange={e=>set('display_name',e.target.value)} placeholder={base.display_name}/></label>
   <label>Tagline<input maxLength={160} value={values.tagline} onChange={e=>set('tagline',e.target.value)} placeholder={base.tagline}/></label>
   <label>Accent color<input maxLength={7} pattern="#[0-9a-fA-F]{6}" value={values.accent_color} onChange={e=>set('accent_color',e.target.value)} placeholder={base.accent_color}/></label>
   <div className="branding-preview" style={{borderLeftColor:preview.accent_color}}><strong>{preview.display_name}</strong><small>{preview.tagline}</small></div>
   {error&&<div role="alert" className="banner danger">{error}</div>}
   <div className="branding-actions"><button className="primary-button" disabled={busy}>{busy?'Saving…':'Save branding'}</button><button className="ghost-button" type="button" disabled={busy} onClick={()=>setValues(empty)}>Use defaults</button></div>
 </form>
}
export function BrandingSettings(){
 if(!branding.can_manage_deployment&&!branding.can_manage_organization)return null
 const inherited={display_name:branding.deployment.display_name||defaults.display_name,tagline:branding.deployment.tagline||defaults.tagline,accent_color:branding.deployment.accent_color||defaults.accent_color}
 return <section className="panel branding-settings"><h2>Appearance</h2><div className="branding-grid">
 {branding.can_manage_deployment&&<BrandForm scope="deployment" initial={branding.deployment} base={defaults}/>}
 {branding.can_manage_organization&&<BrandForm scope="organization" initial={branding.organization??empty} base={inherited}/>}
 </div></section>
}
