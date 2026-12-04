'use client';
import {useEffect,useState} from 'react';
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export default function Home(){
 const [domains,setDomains]=useState([]),[summary,setSummary]=useState({}),[file,setFile]=useState(null),[msg,setMsg]=useState('');
 async function load(){try{const [d,s]=await Promise.all([fetch(API+'/api/domains'),fetch(API+'/api/dashboard/summary')]);setDomains(await d.json());setSummary(await s.json());}catch(e){setMsg('API not reachable: '+e.message)}}
 useEffect(()=>{load()},[]);
 async function scanAll(){setMsg('Scanning…');await fetch(API+'/api/scan-all',{method:'POST'});await load();setMsg('Scan completed');}
 async function upload(){if(!file)return;const fd=new FormData();fd.append('file',file);const r=await fetch(API+'/api/import',{method:'POST',body:fd});const j=await r.json();setMsg(JSON.stringify(j));await load();}
 const card=(label,value)=> <div style={{background:'white',padding:18,borderRadius:10,boxShadow:'0 1px 4px #ddd'}}><div style={{color:'#64748b',fontSize:13}}>{label}</div><strong style={{fontSize:28}}>{value??0}</strong></div>;
 return <main style={{maxWidth:1200,margin:'40px auto',padding:20}}>
  <h1>SSL Certificate Manager</h1><p style={{color:'#64748b'}}>Internal certificate inventory and expiry monitoring · Phase 1</p>
  <section style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(150px,1fr))',gap:12,margin:'24px 0'}}>
   {card('Total domains',summary.total_domains)}{card('Valid',summary.valid)}{card('Warning',summary.warning)}{card('Need to renew',summary.need_renew)}{card('Expired',summary.expired)}{card('Check failed',summary.check_failed)}
  </section>
  <section style={{background:'white',padding:20,borderRadius:10,marginBottom:20}}>
   <h3>Import Excel / CSV inventory</h3><input type="file" accept=".csv,.xlsx,.xlsm" onChange={e=>setFile(e.target.files[0])}/>{' '}
   <button onClick={upload}>Import</button>{' '}<button onClick={scanAll}>Scan all domains</button><p>{msg}</p>
  </section>
  <section style={{background:'white',padding:20,borderRadius:10,overflowX:'auto'}}>
   <h3>Certificate inventory</h3><table width="100%" cellPadding="10" style={{borderCollapse:'collapse',textAlign:'left'}}>
   <thead><tr><th>Domain</th><th>SSL Provider</th><th>Issuer</th><th>Expiry</th><th>Days left</th><th>Status</th><th>Source</th></tr></thead>
   <tbody>{domains.map(d=><tr key={d.id} style={{borderTop:'1px solid #e2e8f0'}}><td>{d.hostname}</td><td>{d.ssl_provider||'-'}</td><td>{d.certificate?.issuer||'-'}</td><td>{d.certificate?.valid_until?new Date(d.certificate.valid_until).toLocaleDateString():'-'}</td><td>{d.certificate?.days_remaining??'-'}</td><td>{d.certificate?.status||'UNCHECKED'}</td><td>{d.source}</td></tr>)}</tbody>
   </table></section>
 </main>
}
