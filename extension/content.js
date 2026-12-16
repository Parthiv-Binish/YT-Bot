const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const seen=new Set();
let streamCache=null, lastHeartbeat=0, busy=false;
function videoId(){
 const u=new URL(location.href);
 return u.searchParams.get("v") || (u.pathname.startsWith("/live/")?u.pathname.split("/")[2]:"");
}
async function config(){
 const c=await chrome.storage.local.get(["apiUrl","token","enabled"]);
 return {apiUrl:(c.apiUrl||"").replace(/\/$/,""),token:c.token||"",enabled:c.enabled!==false};
}
async function api(path,opts={}){
 const c=await config();
 if(!c.apiUrl||!c.token) throw new Error("Configure YT-Bot extension first.");
 const r=await fetch(c.apiUrl+path,{...opts,headers:{"Content-Type":"application/json","Authorization":"Bearer "+c.token,...opts.headers}});
 const d=await r.json().catch(()=>({}));
 if(!r.ok) throw new Error(d.detail||"Backend request failed");
 return d;
}
function textOf(el,selector){return el.querySelector(selector)?.textContent?.trim()||"";}
function getChatInput(){
 return document.querySelector("yt-live-chat-text-input-field-renderer #input") ||
        document.querySelector("#input[contenteditable=true]") ||
        document.querySelector("div[contenteditable=true][aria-label]");
}
async function sendToChat(message){
 const input=getChatInput();
 if(!input) throw new Error("YouTube chat input not found. Open the chat and sign in.");
 input.focus();
 input.textContent=message;
 input.dispatchEvent(new InputEvent("input",{bubbles:true,inputType:"insertText",data:message}));
 await sleep(250);
 const btn=document.querySelector("yt-live-chat-text-input-field-renderer #send-button button") ||
           document.querySelector("#send-button button") ||
           document.querySelector("button[aria-label*='Send']");
 if(!btn) throw new Error("YouTube send button not found.");
 btn.click();
 await sleep(350);
}
async function processMessage(el,vid){
 const msg=textOf(el,"#message");
 const author=textOf(el,"#author-name");
 const id=el.getAttribute("id") || el.getAttribute("data-id") || "";
 const key=id || (author+"|"+msg+"|"+textOf(el,"#timestamp"));
 if(!msg||!author||seen.has(key)) return;
 seen.add(key); if(seen.size>1500) seen.clear();
 const ownType=(el.getAttribute("author-type")||"").toLowerCase();
 if(ownType==="owner"||ownType==="moderator") return;
 if(busy) return;
 busy=true;
 try{
   const result=await api("/api/extension/reply",{method:"POST",body:JSON.stringify({video_id:vid,message_id:vid+":"+key,author,message:msg,title:document.title||"YouTube Live"})});
   if(result.send&&result.reply){
     await sendToChat(result.reply);
     await api("/api/extension/result",{method:"POST",body:JSON.stringify({message_id:vid+":"+key,status:"sent"})});
   }
 }catch(e){console.warn("[YT-Bot]",e.message);}
 finally{busy=false;}
}
async function start(){
 const vid=videoId(); if(!vid) return;
 const c=await config(); if(!c.enabled||!c.apiUrl||!c.token) return;
 try{
   if(Date.now()-lastHeartbeat>20000){await api("/api/extension/heartbeat",{method:"POST"});lastHeartbeat=Date.now();}
   if(!streamCache||streamCache.video_id!==vid){
     streamCache=await api("/api/extension/stream/"+encodeURIComponent(vid));
   }
   const nodes=document.querySelectorAll("yt-live-chat-text-message-renderer");
   for(const el of nodes) await processMessage(el,vid);
 }catch(e){console.debug("[YT-Bot]",e.message);streamCache=null;}
}
setInterval(start,1800);
