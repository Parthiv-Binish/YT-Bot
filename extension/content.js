const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const seen=new Set();
const ownReplies=new Set();
let streamCache=null,lastHeartbeat=0,busy=false,baselineVideo="",baselineStarted=0,baselineDone=false;
function videoId(){
 const u=new URL(location.href);
 return u.searchParams.get("v")||(u.pathname.startsWith("/live/")?u.pathname.split("/")[2]:"");
}
async function config(){
 const c=await chrome.storage.local.get(["apiUrl","token","enabled"]);
 return {apiUrl:(c.apiUrl||"").replace(/\/$/,""),token:c.token||"",enabled:c.enabled!==false};
}
async function api(path,options={}){
 const response=await chrome.runtime.sendMessage({type:"YT_BOT_API",path,options});
 if(!response?.ok)throw new Error(response?.error||"Backend request failed");
 return response.data;
}
function textOf(el,selector){return el.querySelector(selector)?.textContent?.trim()||"";}
function messageKey(el){
 const message=textOf(el,"#message"),author=textOf(el,"#author-name");
 const domId=el.getAttribute("id")||el.getAttribute("data-id")||"";
 return domId||(author+"|"+message+"|"+textOf(el,"#timestamp"));
}
function getChatInput(){
 return document.querySelector("yt-live-chat-text-input-field-renderer #input")||
        document.querySelector("#input[contenteditable=true]")||
        document.querySelector("div[contenteditable=true][aria-label]");
}
async function sendToChat(message){
 const input=getChatInput();
 if(!input)throw new Error("YouTube chat input not found. Open the chat and sign in.");
 input.focus();input.textContent=message;
 input.dispatchEvent(new InputEvent("input",{bubbles:true,inputType:"insertText",data:message}));
 await sleep(250);
 const button=document.querySelector("yt-live-chat-text-input-field-renderer #send-button button")||
              document.querySelector("#send-button button")||
              document.querySelector("button[aria-label*='Send']");
 if(!button)throw new Error("YouTube send button not found.");
 button.click();await sleep(350);
}
async function processMessage(el,vid){
 const message=textOf(el,"#message"),author=textOf(el,"#author-name"),key=messageKey(el);
 if(!message||!author||seen.has(key)||ownReplies.has(message)||busy)return;
 const ownType=(el.getAttribute("author-type")||"").toLowerCase();
 if(ownType==="owner"||ownType==="moderator"){seen.add(key);return;}
 seen.add(key);busy=true;
 const messageId=vid+":"+key;
 try{
   const result=await api("/api/extension/reply",{method:"POST",body:JSON.stringify({video_id:vid,message_id:messageId,author,message,title:document.title||"YouTube Live"})});
   if(result.send&&result.reply){
     ownReplies.add(result.reply);
     await sendToChat(result.reply);
     await api("/api/extension/result",{method:"POST",body:JSON.stringify({message_id:messageId,status:"sent"})});
   }
 }catch(error){console.warn("[YT-Bot]",error.message);}
 finally{busy=false;}
}
async function start(){
 const vid=videoId();if(!vid)return;
 const c=await config();if(!c.enabled||!c.apiUrl||!c.token)return;
 try{
   if(Date.now()-lastHeartbeat>20000){await api("/api/extension/heartbeat",{method:"POST"});lastHeartbeat=Date.now();}
   if(!streamCache||streamCache.video_id!==vid){
     streamCache=await api("/api/extension/stream/"+encodeURIComponent(vid));
     baselineVideo=vid;baselineStarted=Date.now();baselineDone=false;
     return;
   }
   const nodes=document.querySelectorAll("yt-live-chat-text-message-renderer");
   if(baselineVideo!==vid){baselineVideo=vid;baselineStarted=Date.now();baselineDone=false;return;}
   if(!baselineDone){
     if(Date.now()-baselineStarted<4000)return;
     for(const node of nodes){const key=messageKey(node);if(key)seen.add(key);}
     baselineDone=true;
     return;
   }
   for(const node of nodes)await processMessage(node,vid);
 }catch(error){console.debug("[YT-Bot]",error.message);streamCache=null;}
}
setInterval(start,1800);
