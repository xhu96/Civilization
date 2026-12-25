import { currentLanguage, setLanguage } from "../i18n/index.js";

export function initSettings() {
  const button=document.getElementById("btn-settings");
  const dialog=document.getElementById("settings");
  const choice=dialog.querySelector("select");
  const error=dialog.querySelector("[role=status]");
  const sync=()=>{choice.value=currentLanguage();};
  button.onclick=()=>{
    sync();
    error.hidden=true;
    dialog.showModal();
    choice.focus();
  };
  dialog.querySelector("[data-done]").onclick=()=>dialog.close();
  dialog.addEventListener("click",event=>{
    if(event.target!==dialog) return;
    const r=dialog.getBoundingClientRect();
    if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom) dialog.close();
  });
  // The native dialog handles Escape and tab order. Map shortcuts must not close the city or the current round underneath.
  dialog.addEventListener("keydown",event=>event.stopPropagation());
  dialog.addEventListener("close",()=>(button.offsetWidth ? button : document.getElementById("btn-menu")).focus({preventScroll:true}));
  choice.onchange=async()=>{
    const selected=choice.value;
    error.hidden=true;
    try {await setLanguage(selected);}
    catch {sync(); error.hidden=false;}
  };
  document.addEventListener("albciv:language",sync);
}
