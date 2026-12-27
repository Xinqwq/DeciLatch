'use strict';
// Applied in the head before styles load. The server disallows inline scripts.
const palettes = {
  "apple": "苹果极简",
  "celadon": "汝窑天青",
  "ming": "宣纸朱砂",
  "sage": "青林护眼",
  "linear": "暮紫星夜",
  "obsidian": "黑金曜石"
};
const themeKey='kanban.theme';
try{
  const saved=localStorage.getItem(themeKey);
  if(Object.hasOwn(palettes,saved))document.documentElement.dataset.theme=saved;
}catch{ /* Browsing with storage disabled uses the default theme. */ }
