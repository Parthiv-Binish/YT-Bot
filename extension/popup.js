const $=id=>document.getElementById(id);
const statusEl=$("status"),manager=$("manager"),streamsEl=$("streams");
function status(message,kind=""){statusEl.textContent=message;statusEl.className="status "+kind;}
async function api(path,options={}){
 const result=await chrome.runtime.sendMessage({type:"YT_BOT_API",path,options});
 if(!result?.ok)throw new Error(result?.error||"Request failed");
 return result.data;
}
function makeButton(label,cls,fn){const b=document.createElement("button");b.textContent=label;if(cls)b.className=cls;b.addEventListener("click",fn);return b;}
async function load(){
 const data=await api("/api/status");
 $("dryRun").checked=!!data.dry_run;$("limit").value=data.daily_limit||80;
 status((data.extension_active?"Extension active":"Backend connected • Open a YouTube livestream chat")+
 " | Gemini: "+(data.gemini_configured?"ready":"API key missing")+" | Mode: "+(data.dry_run?"TEST":"LIVE")+
 " | Sent today: "+data.sent_today+"/"+data.daily_limit,data.gemini_configured?"ok":"err");
 manager.classList.remove("hidden");await loadStreams();
}
async function loadStreams(){
 const rows=await api("/api/streams");streamsEl.replaceChildren();
 if(!rows.length){const p=document.createElement("p");p.className="tiny";p.textContent="No livestreams added yet.";streamsEl.append(p);return;}
 for(const stream of rows){
  const card=document.createElement("div");card.className="stream";
  const title=document.createElement("strong");title.textContent=stream.title||"YouTube Live";card.append(title);
  const meta=document.createElement("div");meta.className="meta";meta.textContent=stream.video_id+" • "+(stream.enabled?"Enabled":"Paused")+" • "+(stream.auto_reply?"Auto-reply ON":"Auto-reply OFF");card.append(meta);
  const actions=document.createElement("div");actions.className="actions";
  actions.append(makeButton(stream.enabled?"Pause":"Enable","secondary",async()=>{try{await api("/api/streams/"+stream.id,{method:"PATCH",body:JSON.stringify({enabled:!stream.enabled})});await loadStreams();}catch(e){status(e.message,"err");}}));
  actions.append(makeButton(stream.auto_reply?"Replies ON":"Replies OFF","secondary",async()=>{try{await api("/api/streams/"+stream.id,{method:"PATCH",body:JSON.stringify({auto_reply:!stream.auto_reply})});await loadStreams();}catch(e){status(e.message,"err");}}));
  actions.append(makeButton("Remove","danger",async()=>{if(!confirm("Remove this livestream?"))return;try{await api("/api/streams/"+stream.id,{method:"DELETE"});await loadStreams();}catch(e){status(e.message,"err");}}));
  card.append(actions);streamsEl.append(card);
 }
}
$("save").addEventListener("click",async()=>{
 const apiUrl=$("api").value.trim().replace(/\/$/,""),token=$("token").value.trim();
 if(!apiUrl||!token){status("Enter the Render API URL and admin password.","err");return;}
 await chrome.storage.local.set({apiUrl,token,enabled:true});
 try{await load();status("Connected successfully. Add a livestream below.","ok");}
 catch(e){manager.classList.add("hidden");status("Connection failed: "+e.message,"err");}
});
$("add").addEventListener("click",async()=>{
 const url=$("streamUrl").value.trim(),title=$("streamTitle").value.trim()||"YouTube Live";
 if(!url){status("Paste a livestream URL first.","err");return;}
 try{await api("/api/streams",{method:"POST",body:JSON.stringify({url,title,auto_reply:true})});$("streamUrl").value="";$("streamTitle").value="";await load();status("Livestream added. Open its chat on YouTube.","ok");}
 catch(e){status(e.message,"err");}
});
$("saveSettings").addEventListener("click",async()=>{
 try{const daily_limit=Number($("limit").value);if(!Number.isInteger(daily_limit)||daily_limit<1||daily_limit>500)throw new Error("Daily limit must be 1–500.");await api("/api/settings",{method:"PATCH",body:JSON.stringify({dry_run:$("dryRun").checked,daily_limit})});await load();status("Reply settings saved.","ok");}
 catch(e){status(e.message,"err");}
});
$("refresh").addEventListener("click",async()=>{try{await load();}catch(e){status(e.message,"err");}});
chrome.storage.local.get(["apiUrl","token"]).then(async v=>{$("api").value=v.apiUrl||"https://yt-bot-api.onrender.com";$("token").value=v.token||"";if(v.apiUrl&&v.token){try{await load();}catch(e){status("Connect again: "+e.message,"err");}}});