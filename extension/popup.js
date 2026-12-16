const api=document.getElementById("api"),token=document.getElementById("token"),status=document.getElementById("status");
chrome.storage.local.get(["apiUrl","token"]).then(v=>{api.value=v.apiUrl||"";token.value=v.token||"";});
document.getElementById("save").addEventListener("click",async()=>{
 const apiUrl=api.value.trim().replace(/\/$/,""),secret=token.value.trim();
 if(!apiUrl||!secret){status.textContent="Enter both values.";return;}
 await chrome.storage.local.set({apiUrl,token:secret,enabled:true});
 status.textContent="Saved. Reload the YouTube livestream tab.";
});