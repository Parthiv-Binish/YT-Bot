chrome.runtime.onMessage.addListener((message,sender,sendResponse)=>{
  if(message?.type!=="YT_BOT_API") return;
  (async()=>{
    const config=await chrome.storage.local.get(["apiUrl","token"]);
    const apiUrl=(config.apiUrl||"").replace(/\/$/,"");
    if(!apiUrl||!config.token) throw new Error("Configure YT-Bot extension first.");
    const response=await fetch(apiUrl+message.path,{
      ...message.options,
      headers:{"Content-Type":"application/json","Authorization":"Bearer "+config.token,...(message.options?.headers||{})}
    });
    const data=await response.json().catch(()=>({}));
    if(!response.ok) throw new Error(data.detail||"Backend request failed");
    sendResponse({ok:true,data});
  })().catch(error=>sendResponse({ok:false,error:error.message}));
  return true;
});
