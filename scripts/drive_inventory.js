// Evaluate this function in the Codex connector runtime. No secrets or raw file downloads.
(async function driveInventory(folderUrl, drive, workers=5) {
  const began = new Date().toISOString();
  const seen = new Set(), dirs = [], entries = [], files = [];
  async function call(method, args) {
    for (let i=0; i<4; ++i) {
      try {
        const r = await drive[method](args);
        if (!r.isError && r.structuredContent) return r.structuredContent;
      } catch {}
      if (i<3) await new Promise(resolve=>setTimeout(resolve,750*2**i));
    }
    throw Error("Drive read failed: "+method);
  }
  const meta = id => call("get_file_metadata",{fileId:id,fields:"id,name,webViewLink,parents,size,sha256Checksum,modifiedTime,mimeType,trashed"});
  async function pool(items,job) {
    let cursor=0;
    await Promise.all(Array.from({length:Math.max(1,Math.min(8,workers))},async()=>{
      while(cursor<items.length) await job(items[cursor++]);
    }));
  }
  const match = folderUrl.match(/^https:\/\/drive\.google\.com\/drive\/(?:u\/\d+\/)?folders\/([\w-]+)/);
  if (!match) throw Error("Use an exact Google Drive folder link");
  const root = await meta(match[1]);
  if (root.id!==match[1] || root.mime_type!=="application/vnd.google-apps.folder") throw Error("Folder unavailable");
  let level=[{id:root.id,url:folderUrl,path:""}];
  while(level.length) {
    const next=[];
    await pool(level,async d=>{
      if(seen.has(d.id)) throw Error("Repeated folder");
      seen.add(d.id);
      const tokens=new Set();
      let page_token;
      do {
        const page=await call("list_folder_page",{url:d.url,page_size:100,page_token});
        if(!Array.isArray(page.files)) throw Error("Incomplete listing");
        for(const f of page.files) {
          if(!f.id || !f.title || /[\\/]/.test(f.title)) throw Error("Unusable name or ID");
          const path=d.path+f.title;
          if(f.file_or_folder==="folder") {
            dirs.push({path,id:f.id,parent:d.id});
            next.push({id:f.id,path:path+"/",url:f.url || f.display_url});
          } else files.push({path,id:f.id,parent:d.id,title:f.title});
        }
        page_token=page.next_page_token;
        if(page_token && tokens.has(page_token)) throw Error("Repeated page token");
        tokens.add(page_token);
      } while(page_token);
    });
    level=next;
  }
  await pool(files,async f=>{
    const x=await meta(f.id);
    if(x.id!==f.id || x.title!==f.title || !x.parent_ids?.includes(f.parent) || x.trashed)
      throw Error("File changed during scan: "+f.path);
    entries.push({...f,size:x.size,sha256:x.sha256_checksum,modified:x.modified_time});
  });
  return {schema:1,source:"Google Drive",root:root.id,name:root.title,url:folderUrl,began,
          checked:new Date().toISOString(),dirs,files:entries.sort((a,b)=>a.path.localeCompare(b.path)),complete:true};
})
