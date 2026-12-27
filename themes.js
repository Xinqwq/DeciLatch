'use strict';
// Applied in the head before styles load. The server disallows inline scripts.
const palettes = {
  "apple": tr('苹果极简'),
  "celadon": tr('汝窑天青'),
  "ming": tr('宣纸朱砂'),
  "sage": tr('青林护眼'),
  "linear": tr('暮紫星夜'),
  "obsidian": tr('黑金曜石')
};
const themeKey='kanban.theme';
try{
  const saved=localStorage.getItem(themeKey);
  if(Object.hasOwn(palettes,saved))document.documentElement.dataset.theme=saved;
}catch{ /* Browsing with storage disabled uses the default theme. */ }
