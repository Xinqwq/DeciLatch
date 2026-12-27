'use strict';

const uiPreferenceKey='kanban.language';
const UI_PREF=(()=>{
  const temporary=window.history?.state?.language;
  if(['auto','zh','ja','en'].includes(temporary))return temporary;
  try{
    const saved=localStorage.getItem(uiPreferenceKey);
    if(['zh','ja','en'].includes(saved))return saved;
  }catch{ /* Private browsing may disable local storage. */ }
  return 'auto';
})();

function systemLanguage(){
  if(['zh','ja','en'].includes(window.KANBAN_SYSTEM))return window.KANBAN_SYSTEM;
  const primary=(navigator.language || 'en').toLowerCase().split('-')[0];
  return primary==='zh' || primary==='ja'?primary:'en';
}
const UI_LANG=UI_PREF==='auto'?systemLanguage():UI_PREF;
document.documentElement.lang=UI_LANG==='zh'?'zh-CN':UI_LANG;

function tr(key,...values){
  const text=UI_LANG==='zh'?key:TRANSLATIONS[key]?.[UI_LANG==='ja'?0:1] ?? key;
  return values.length?text.replace(/\{(\d+)\}/g,(match,index)=>index<values.length?String(values[index]):match):text;
}

function localizePage(){
  // Translate the static template once, before the deferred board inserts user content.
  document.title=tr(document.title);
  const texts=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(texts.nextNode()){
    const node=texts.currentNode,key=node.data.trim();
    if(!key || node.parentElement.matches('option[lang]'))continue;
    const label=tr(key);
    if(label!==key)node.data=node.data.replace(key,()=>label);
  }
  for(const attr of ['aria-label','placeholder','title','alt']){
    for(const node of document.querySelectorAll('['+attr+']')){
      node.setAttribute(attr,tr(node.getAttribute(attr)));
    }
  }
  const picker=document.getElementById('language');
  picker.value=UI_PREF;
  document.getElementById('languageCode').textContent={zh:'中',ja:'日',en:'EN'}[UI_LANG];
  picker.title=tr('界面语言')+' · '+picker.selectedOptions[0].textContent;
  const notify=pref=>window.dispatchEvent(new CustomEvent('kanban-language',{detail:pref}));
  picker.addEventListener('change',()=>{
    let temporary=false;
    try{localStorage.setItem(uiPreferenceKey,picker.value)}catch{temporary=true}
    // If browser storage is blocked, keep the choice in this tab across reloads.
    if(temporary || window.history?.state?.language)
      window.history.replaceState({...window.history.state,language:temporary?picker.value:null},'');
    notify(picker.value);
  });
  window.addEventListener('languagechange',()=>{
    // Reloading also refreshes the OS preference supplied by /system.js.
    if(picker.value==='auto')notify('auto');
  });
}

if(!document.body){
  document.addEventListener('readystatechange',localizePage,{once:true});
}else{
  localizePage();
}
