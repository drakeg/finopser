export type Brand={display_name:string;tagline:string;accent_color:string}
type Branding={effective:Brand;deployment:Brand;organization:Brand|null;can_manage_deployment:boolean;can_manage_organization:boolean}
export const defaults:Brand={display_name:'Finopser',tagline:'Cloud governance & FinOps',accent_color:'#315fba'}
export const empty:Brand={display_name:'',tagline:'',accent_color:''}
const fallback:Branding={effective:defaults,deployment:empty,organization:null,can_manage_deployment:false,can_manage_organization:false}
export let branding:Branding=fallback

export async function loadBranding(){
  try{
    const response=await fetch('/api/branding/',{credentials:'include',cache:'no-store'})
    branding=response.ok?await response.json() as Branding:fallback
  }catch{branding=fallback}
  document.title=branding.effective.display_name
  const accent=branding.effective.accent_color
  document.documentElement.style.setProperty('--brand-accent',/^#[0-9a-fA-F]{6}$/.test(accent)?accent:defaults.accent_color)
}

