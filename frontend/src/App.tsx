import { useEffect, useState } from "react";
import { Film, FolderKanban, Plus, RefreshCw, ShieldCheck, ArrowLeft, Upload, Download, Trash2, Layers } from "lucide-react";

type Project = { id: string; name: string; description: string; project_type: string; status: string };
type Episode = { id: string; episode_number: number; title: string; status: string };
type Asset = { id: string; filename: string; mime_type: string; size_bytes: number };
const API = "/api/v1";

export default function App() {
  const [token,setToken]=useState(sessionStorage.getItem("token")||"");
  const [email,setEmail]=useState(""); const [password,setPassword]=useState(""); const [fullName,setFullName]=useState("");
  const [projects,setProjects]=useState<Project[]>([]); const [activeProject,setActiveProject]=useState<Project|null>(null);
  const [episodes,setEpisodes]=useState<Episode[]>([]); const [assets,setAssets]=useState<Asset[]>([]);
  const [error,setError]=useState(""); const [busy,setBusy]=useState(false);

  async function request(path:string,init:RequestInit={}) {
    const headers:Record<string,string>={};
    if(!(init.body instanceof FormData)) headers["Content-Type"]="application/json";
    if(token) headers.Authorization=`Bearer ${token}`;
    Object.assign(headers,init.headers||{});
    const response=await fetch(API+path,{...init,headers});
    if(!response.ok){const body=await response.json().catch(()=>({}));if(response.status===401){sessionStorage.removeItem("token");setToken("");}throw new Error(body.detail||`Request failed (${response.status})`);}
    return response.status===204?null:response.json();
  }
  async function loadProjects(){if(!token)return;setBusy(true);setError("");try{setProjects(await request("/projects"));}catch(e){setError(e instanceof Error?e.message:"Unable to load projects");}finally{setBusy(false);}}
  async function loadProjectData(project:Project){setActiveProject(project);setBusy(true);setError("");try{const [ep,as]=await Promise.all([request(`/projects/${project.id}/episodes`),request(`/projects/${project.id}/assets`)]);setEpisodes(ep);setAssets(as);}catch(e){setError(e instanceof Error?e.message:"Unable to load project data");}finally{setBusy(false);}}
  useEffect(()=>{void loadProjects();},[token]);
  async function authenticate(path:string){setBusy(true);setError("");try{const data=await request(path,{method:"POST",body:JSON.stringify(path.endsWith("register")?{email,password,full_name:fullName}:{email,password})});sessionStorage.setItem("token",data.access_token);setToken(data.access_token);}catch(e){setError(e instanceof Error?e.message:"Authentication failed");}finally{setBusy(false);}}
  async function addProject(){const projectName=window.prompt("Project name");if(!projectName?.trim())return;setBusy(true);setError("");try{await request("/projects",{method:"POST",body:JSON.stringify({name:projectName.trim(),project_type:"anime_3d"})});await loadProjects();}catch(e){setError(e instanceof Error?e.message:"Could not create project");}finally{setBusy(false);}}
  async function addEpisode(){if(!activeProject)return;const title=window.prompt("Episode title");if(!title?.trim())return;const next=(episodes.reduce((m,e)=>Math.max(m,e.episode_number),0)+1);setBusy(true);try{await request(`/projects/${activeProject.id}/episodes`,{method:"POST",body:JSON.stringify({episode_number:next,title:title.trim()})});await loadProjectData(activeProject);}catch(e){setError(e instanceof Error?e.message:"Could not create episode");}finally{setBusy(false);}}
  async function uploadAsset(file?:File){if(!file||!activeProject)return;const data=new FormData();data.append("file",file);setBusy(true);try{await request(`/projects/${activeProject.id}/assets`,{method:"POST",body:data});await loadProjectData(activeProject);}catch(e){setError(e instanceof Error?e.message:"Upload failed");}finally{setBusy(false);}}
  async function downloadAsset(asset:Asset){try{const response=await fetch(API+`/assets/${asset.id}/download`,{headers:{Authorization:`Bearer ${token}`}});if(!response.ok)throw new Error("Download failed");const url=URL.createObjectURL(await response.blob());const link=document.createElement("a");link.href=url;link.download=asset.filename;link.click();window.setTimeout(()=>URL.revokeObjectURL(url),1500);}catch(e){setError(e instanceof Error?e.message:"Download failed");}}
  async function deleteAsset(asset:Asset){if(!window.confirm(`Delete ${asset.filename}?`))return;try{await request(`/assets/${asset.id}`,{method:"DELETE"});if(activeProject)await loadProjectData(activeProject);}catch(e){setError(e instanceof Error?e.message:"Delete failed");}}
  async function logout(){try{await fetch(API+"/auth/logout",{method:"POST",headers:{Authorization:`Bearer ${token}`}});}catch{}finally{sessionStorage.removeItem("token");setToken("");setProjects([]);setActiveProject(null);}}
  function formatBytes(n:number){return n<1024?`${n} B`:n<1048576?`${(n/1024).toFixed(1)} KB`:`${(n/1048576).toFixed(1)} MB`;}

  return <main className="shell">
    <header><div className="brand"><Film/><span>AI ANIMATION <b>PRODUCTION COMPANY</b></span></div><small>PHASE 01 · FOUNDATION</small></header>
    {!token?<section className="auth"><div className="eyebrow"><ShieldCheck size={16}/> PRIVATE PRODUCTION WORKSPACE</div><h1>Build your next<br/><em>animated universe.</em></h1><p>Create and organize your production projects. AI generation is not enabled in this phase.</p><label>Full name (registration)</label><input value={fullName} onChange={e=>setFullName(e.target.value)} placeholder="Your name"/><label>Email</label><input type="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/><label>Password</label><input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="At least 10 characters"/><div className="actions"><button disabled={busy} onClick={()=>void authenticate("/auth/login")}>Sign in</button><button className="secondary" disabled={busy||!fullName.trim()} onClick={()=>void authenticate("/auth/register")}>Create account</button></div>{error&&<p className="error">{error}</p>}</section>:
    <section className="workspace">
      {activeProject?<><button className="quiet" onClick={()=>setActiveProject(null)}><ArrowLeft size={16}/> All projects</button><div className="welcome"><div><div className="eyebrow">PROJECT WORKSPACE</div><h1>{activeProject.name}</h1><p>{activeProject.description||"Organize episodes and production assets."}</p></div></div>
        <div className="section-head"><h2><Layers size={18}/> Episodes</h2><button disabled={busy} onClick={()=>void addEpisode()}><Plus size={16}/> Add episode</button></div>
        <div className="grid">{episodes.map(ep=><article key={ep.id}><small>EPISODE {String(ep.episode_number).padStart(2,"0")}</small><h3>{ep.title}</h3><p>{ep.status}</p></article>)}</div>{!episodes.length&&<div className="empty">No episodes yet. Add your first episode.</div>}
        <div className="section-head"><h2><FolderKanban size={18}/> Assets</h2><label className="upload-button"><Upload size={16}/> Upload file<input type="file" hidden accept=".png,.jpg,.jpeg,.webp,.glb,.gltf,.pdf,.txt,.json" onChange={e=>{void uploadAsset(e.target.files?.[0]);e.currentTarget.value="";}}/></label></div>
        <div className="asset-list">{assets.map(asset=><div className="asset-row" key={asset.id}><div><b>{asset.filename}</b><small>{asset.mime_type} · {formatBytes(asset.size_bytes)}</small></div><button className="icon-button" aria-label={`Download ${asset.filename}`} onClick={()=>void downloadAsset(asset)}><Download size={16}/></button><button className="icon-button danger" aria-label={`Delete ${asset.filename}`} onClick={()=>void deleteAsset(asset)}><Trash2 size={16}/></button></div>)}</div>{!assets.length&&<div className="empty">No assets uploaded yet.</div>}
      </>:<><div className="welcome"><div><div className="eyebrow">YOUR PRODUCTION DESK</div><h1>My Projects</h1><p>Persistent home for your original stories and productions.</p></div><button disabled={busy} onClick={()=>void addProject()}><Plus size={17}/> New project</button></div><div className="grid">{projects.map(p=><article className="project-card" key={p.id} onClick={()=>void loadProjectData(p)} role="button" tabIndex={0} onKeyDown={e=>{if(e.key==="Enter")void loadProjectData(p);}}><FolderKanban/><h3>{p.name}</h3><p>{p.description||"No description yet."}</p><small>{p.project_type} · {p.status}</small></article>)}</div>{!projects.length&&!busy&&<div className="empty"><Film size={34}/><h2>Your studio starts here</h2><p>Create your first production project.</p></div>}</>}
      {error&&<p className="error">{error}</p>}<button className="quiet" onClick={()=>void loadProjects()}><RefreshCw size={15}/> Refresh</button><button className="quiet" onClick={()=>void logout()}>Sign out</button>
    </section>}
    <footer>Independent project foundation · No simulated AI generation</footer>
  </main>;
}
