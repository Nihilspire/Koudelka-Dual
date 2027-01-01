#!/usr/bin/env python3
"""Every page of the menu at ten screen shapes (0.14; Dual Playbook 05 "Menus"; until 0.13 this looked at SETTINGS > LINK, now menu_pages_test's):
buttons at least 42 px tall and 6 px apart, all one width, their words inside them; no word cut off, off the screen or over another; every
row reached by scrolling, with its whole note in the line under it and the row still in view; nothing moves as the cursor does, or when a
button asks SURE?.
  python3 menu_layout_test.py [size ...]   (menu_mock.py's SIZES; all by default). KD_SHOTS=folder keeps a picture of each page."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_mock import *
from playwright.sync_api import sync_playwright
check, errs, OUT = Checks(), [], os.environ.get('KD_SHOTS')
AUDIT = r"""()=>{
 const sc=document.querySelector('.screen.on'),W=innerWidth,H=innerHeight,o=[],R=e=>e.getBoundingClientRect(),lab=e=>e.getAttribute('aria-label')||e.dataset.key;
 const std=sc.classList.contains('std'),body=sc.querySelector('.body'),scrolls=e=>{let p=e.parentElement;while(p&&p!==sc){const c=getComputedStyle(p).overflowY;if((c==='auto'||c==='scroll')&&p.scrollHeight>p.clientHeight+1)return p;p=p.parentElement}return null};
 /* the words: on the screen, not cut, none over another */
 const words=()=>{const l=[...sc.querySelectorAll('[data-t]')].filter(e=>e.dataset.t.trim()&&R(e).width>0&&getComputedStyle(e).visibility!=='hidden'),z=[];
  for(const e of l){const r=R(e),s=scrolls(e);if(r.left<-.6||r.right>W+.6)z.push('off the side: '+e.dataset.t);if(!s&&(r.top<-.6||r.bottom>H+.6))z.push('off the screen: '+e.dataset.t);
   if(e.scrollWidth>e.clientWidth+1.5&&getComputedStyle(e).overflowX!=='visible')z.push('cut: '+e.dataset.t);
   let p=e.parentElement;while(p&&p!==sc){if(getComputedStyle(p).overflowX!=='visible'){const q=R(p);if(r.left<q.left-.8||r.right>q.right+.8||getComputedStyle(p).overflowY==='hidden'&&(r.top<q.top-.8||r.bottom>q.bottom+.8)){z.push('cut by '+(p.id||p.className)+': '+e.dataset.t);break}}p=p.parentElement}}
  for(const e of sc.querySelectorAll('.line [data-t]'))if(/\.\.$/.test(e.dataset.t)&&!/\.\.\.$/.test(e.dataset.t))z.push('a line cut short: '+e.dataset.t);
  for(let i=0;i<l.length;i++)for(let j=i+1;j<l.length;j++){const a=R(l[i]),b=R(l[j]);if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1.5&&scrolls(l[i])===scrolls(l[j]))z.push('over each other: '+l[i].dataset.t+' / '+l[j].dataset.t)}
  return z};
 o.push(...words());
 /* SAVE STATES: what a card holds stays inside it */
 for(const c of sc.querySelectorAll('.card')){const q=R(c);for(const e of c.querySelectorAll('.nav,.pic,[data-t]')){const r=R(e);if(r.left<q.left+1||r.right>q.right-1||r.top<q.top||r.bottom>q.bottom)o.push('out of its card: '+(e.dataset.key||e.dataset.t||'the picture')+' '+[r.left-q.left,q.right-r.right,r.top-q.top,q.bottom-r.bottom].map(v=>v.toFixed(1)))}}
 /* the bar under a page's rows: 6 px clear of them */
 {const k=sc.querySelector('.kbar');if(k&&body&&R(k).top-R(body).bottom<5.5)o.push('the bar is '+(R(k).top-R(body).bottom).toFixed(1)+' px under the rows')}
 if(std){
  const bs=[...sc.querySelectorAll('.mcol .mb, .mcol .kb')],ws=[...new Set(bs.filter(e=>e.matches('.mb')).map(e=>Math.round(R(e).width)))];if(ws.length>1)o.push('widths '+ws);
  const all=bs.concat([...sc.querySelectorAll('.kbar .mb')]);
  for(const e of all){const r=R(e);if(r.height<41.5)o.push(lab(e)+': '+r.height.toFixed(1)+' px tall');for(const t of e.querySelectorAll('[data-t]')){const q=R(t);if(q.left<r.left-.6||q.right>r.right+.6)o.push('words out of the button: '+lab(e))}}
  for(let i=0;i<all.length;i++)for(let j=i+1;j<all.length;j++){const a=R(all[i]),b=R(all[j]);if(scrolls(all[i])===scrolls(all[j])&&Math.min(a.right,b.right)-Math.max(a.left,b.left)>2){const g=Math.max(b.top-a.bottom,a.top-b.bottom);if(g<5.5)o.push(lab(all[i])+' and '+lab(all[j])+': '+g.toFixed(1)+' px apart')}}
 }
 /* every row can be reached, and shows its note whole while the row stays in view */
 const col=sc.querySelector('.mcol'),at=()=>col&&body?R(col).top+body.scrollTop:0;let was=null;
 for(const e of [...sc.querySelectorAll('[data-nav]:not(.off)')]){
  e.focus({preventScroll:true});e.scrollIntoView({block:'nearest'});const n=e.getAttribute('data-note'),l=sc.querySelector('.line');
  if(std&&l){let got=[...l.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' ').replace(/\s+/g,' ').trim();if(n&&!lineMsg[sc.id]&&lineKeep[sc.id]){const d=document.createElement('div');d.innerHTML=lineKeep[sc.id];const k=[...d.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' ').replace(/\s+/g,' ').trim();if(got.startsWith(k+' '))got=got.slice(k.length+1);else o.push('what stays above the note is gone: '+lab(e)+': '+got)}if(n&&!lineMsg[sc.id]&&got!==n.replace(/["<>&]/g,m=>({'"':'&quot;','<':'&lt;','>':'&gt;','&':'&amp;'}[m])).replace(/\s+/g,' ').trim()&&got!==n.replace(/\s+/g,' ').trim())o.push('note cut: '+lab(e)+': '+got);
   const q=R(l);if(q.bottom>H+.6||R(sc.querySelector('.foot')).bottom>H+.6)o.push('the note pushes the foot off: '+lab(e))}
  if(was!==null&&Math.abs(at()-was)>1)o.push('the buttons move as the cursor reaches '+lab(e)+': '+(at()-was).toFixed(1));was=at();
  e.scrollIntoView({block:'nearest'});const r=R(e),s=scrolls(e),q=s?R(s):{top:0,bottom:H};if(r.top<q.top-1.5||r.bottom>q.bottom+1.5)o.push('out of reach: '+lab(e)+' '+[r.top,r.bottom,q.top,q.bottom].map(Math.round));
 }
 return [...new Set(o)]}"""



def picture():
    """a slot's picture, 192 x 144, as the app hands it over"""
    import base64, io
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (192, 144), (40, 50, 70)); g = ImageDraw.Draw(im); g.rectangle((0, 0, 191, 143), outline=(255, 210, 60), width=3); g.ellipse((60, 40, 130, 110), fill=(150, 90, 60)); f = io.BytesIO(); im.save(f, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(f.getvalue()).decode()


ROW = "k=>{const r=document.querySelector('.screen.on [data-key='+k+']').getBoundingClientRect();return [r.left,r.top]}"


def main():
    kd = kit_dir(); K = kit(kd); T0 = 1766500000000; IMG = picture()
    slots = [{'t': T0, 'img': IMG, 'disc': 0, 'w': 192, 'h': 144}, {'t': T0 + 9e6, 'img': '', 'disc': 3}, {'t': 0, 'img': '', 'disc': 0}, {'t': T0, 'img': IMG, 'disc': 2, 'w': 192, 'h': 144}]; resume = {'t': T0, 'img': IMG, 'disc': 3}
    ra = {'on': True, 'user': 'MadeUpPlayer12', 'points': '12345', 'state': 'in', 'saved': 'MadeUpPlayer12', 'game': 'A Made-up Set Name', 'unlocked': 12, 'total': 88}
    full = dict(kit=K, slots=slots, resume=resume, cards=2, ra={**state()['ra'], **ra}, crash='LAST TIME IT CLOSED BY ITSELF. THE REPORT IS IN THE KOUDELKA FOLDER.', opts={'devUnlock': True},
                mods=[{'id': 'mod:a', 'name': 'A made-up code', 'on': True, 'removable': True}, {'id': 'mod:b', 'name': 'Another', 'on': False, 'removable': True}], bios=['made-up.bin'])
    SUB = ['s-picture', 's-game', 's-link', 's-controls', 's-card', 's-system']
    card = {'ts': T0, 'date': '2026-12-24 14:30:00', 'at': T0, 'v': 19, 't': 67554, 'p': [[0, 'Koudelka', 62], [1, 'Edward', 61], [2, 'James', 61]], 'n': {'story': [48, 52], 'boss': [17, 20], 'items': [79, 99], 'rooms': [87, 92]},
            'all': 87, 'areas': [[n, 9, 14, 8, 12] for n in ("CARETAKERS' HOUSE", 'DUNGEON', 'TUNNELS', 'STOREROOMS', 'LIBRARY', 'CHURCH NAVE', 'INNER GROUNDS', 'UNDERGROUND', 'GRAVEYARD', "PATRICK'S HOUSE", 'VESTRY', 'SANCTUARY', 'OUTER WALL', 'BELL TOWER')],
            'dev': 1, 's': [[[.1, .2], [.5, .3], [.9, .2]]], 'u': 1}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        for size in sys.argv[1:] or list(SIZES):
            bad, seen = [], 0
            def look(m, name):
                nonlocal seen
                m.wait(40); z = m.E(AUDIT); seen += 1
                if OUT: os.makedirs(OUT, exist_ok=True); m.pg.screenshot(path=os.path.join(OUT, '%s %s.png' % (size, name)))
                if z: bad.append(name); print('     %s, %s: %s' % (size, name, z[:6]))
            m = Menu(b, state(kit=K, storage=False, discs=[{} for _ in range(4)]), size, errs); look(m, 'launcher, first start'); m.go('s-discs'); look(m, 'discs, none'); m.close()
            m = Menu(b, state(**dict(full, crash='')), size, errs); m.E("kitDue=()=>true;kit.busy=true;kit.err='';kit.of=0;render();document.querySelector('.screen.on [data-key=settings]').focus()"); look(m, 'launcher, reading the disc'); m.on('settings'); a = m.E(ROW, 'settings')
            m.E('kit.of=1020;kit.n=1019;kitShow()'); look(m, 'launcher, making the pictures'); m.on('settings'); c = m.E(ROW, 'settings'); check('%s: the count changes nothing round it' % size, max(abs(a[0] - c[0]), abs(a[1] - c[1])) < 1.5, (a, c)); m.close()
            m = Menu(b, state(**full), size, errs); m.E("c=>{__cards=[c,Object.assign({},c,{ts:c.ts-1,v:17,dev:0})]}", card); m.set('0'); m.go(); look(m, 'launcher')
            m.on('start'); a = m.E(ROW, 'start'); m.press('start'); c = m.E(ROW, 'start'); still = m.label('start') == 'SURE?' and max(abs(a[0] - c[0]), abs(a[1] - c[1])) < 1.5; look(m, 'launcher, SURE'); m.go('s-discs'); look(m, 'discs'); m.go('s-settings'); look(m, 'settings')
            for s in SUB: m.go('s-settings', s); look(m, s[2:])
            m.go('s-settings', 's-picture')
            for js, name in (("__S.bezel='window'", 'the gold frame'), ("__S.bezel='off';__S.opts.screen=2", 'no border, a look'), ('__S.wideHere=false', 'no wide screen'), ("__S.opts.wide=false;__S.bezel='room'", 'WIDESCREEN off')): m.set(js); look(m, 'picture, ' + name)
            m.set('__S.opts.wide=true;__S.wideHere=true;__S.opts.screen=0')
            m.go('s-settings', 's-game')
            for js, name in (('__S.subs=0', 'no subtitles there'), ('__S.opts.subs=false', 'SUBTITLES off')): m.set(js); m.on('subs'); look(m, 'game, ' + name)
            m.set('__S.subs=41;__S.opts.subs=true')
            m.go('s-settings', 's-controls', 's-buttons'); look(m, 'buttons'); m.press('bind8'); look(m, 'buttons, waiting'); m.E('App.bindCancel()'); m.set('0')
            m.go('s-settings', 's-game', 's-mods'); look(m, 'mods'); m.go('s-settings', 's-game', 's-dev'); look(m, 'playtest codes'); m.go('s-settings', 's-system', 's-lic'); look(m, 'licences')
            m.go('s-settings', 's-link'); m.press('cards', 300); look(m, 'signed cards')
            if m.E("!!document.querySelector('.screen.on [data-key=cdmore]')"): m.press('cdmore', 200); look(m, 'signed cards, part by part')
            m.go('s-settings'); m.press('ra', 200); look(m, 'retroachievements'); m.go(); m.press('states', 200); look(m, 'save states')
            m.E("""__dirs['']={path:'/storage/emulated/0/A long folder name for a screen this narrow',parent:'/x',entries:[...Array(14)].map((q,i)=>({name:(i<3?'Folder ':'A disc image with a very long name indeed ')+i+(i<3?'':'.chd'),path:'/f'+i,dir:i<3,disc:i>2,size:6e8}))}"""); m.go('s-discs'); m.press('pick0', 200); look(m, 'file list'); m.close()
            m = Menu(b, state(**dict(full, running=True, panel=True, inserted=2)), size, errs); m.E('openPause()'); m.wait(60); look(m, 'pause menu'); m.on('reset'); a = m.E(ROW, 'reset'); m.press('reset'); c = m.E(ROW, 'reset'); still = still and m.label('reset') == 'SURE?' and max(abs(a[0] - c[0]), abs(a[1] - c[1])) < 1.5; look(m, 'pause menu, SURE'); m.close()
            check('%s: SURE? comes up where the button was' % size, still, (a, c))
            check('%s: %d pages, every row in reach, no word cut or covered' % (size, seen), not bad, bad)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
