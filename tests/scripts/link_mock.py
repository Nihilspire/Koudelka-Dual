# The stand-in for Dual's bridge (window.Native, MainActivity.LinkNative) that link_page_test.py gives the Link page. Not a test
# itself. MOCK % (ram hex, panel true/false): poll() answers from window.__RAM (the 2 MB of main RAM as hex, from kd_ramdump.py);
# __poke(addr, hex) changes it; every other call is recorded in __sends, __geom and __drawer; __ff is the game's speed, __dev the playtest codes.
# 0.14: __cards the end cards handed over (Native.cardSave; window.__cardFail makes it refuse), __full the signing field up or down, __beats the
# freeze report's stages, __look SCREEN LOOK as the page starts, __thumbs the slots' pictures.
def playing(ram):
    """a dump's RAM (hex) with the leader free to walk: both of the player's slots were taken with a message window up, and Link is quiet then (0.14)"""
    b = bytearray.fromhex(ram); u = lambda a: int.from_bytes(b[a & 0x1FFFFF:(a & 0x1FFFFF) + 4], 'little'); A = u(0x800AF470)
    for a in (0x800AE630, A + 0x4C0, u(A + 0x328) + 0x1A4): b[a & 0x1FFFFF:(a & 0x1FFFFF) + 4] = bytes(4)
    return b.hex()


MOCK = """
window.__RAM = %s;
window.__polls = 0; window.__sends = []; window.__geom = []; window.__drawer = [];
window.__poke = function(addr, hex){ var o = (addr %% 0x200000) * 2; __RAM = __RAM.substr(0, o) + hex + __RAM.substr(o + hex.length); };
window.Native = {
  poll: function(host, port, mode, csv, seq){
    window.__polls++;
    setTimeout(function(){
      var pages = csv ? csv.split(',') : [], ok = {}, got = 0;
      pages.forEach(function(p){ var pg = parseInt(p,16) & 0x1FFF; ok[pg.toString(16)] = __RAM.substr(pg*512, 512); got++; });
      onMem({seq: seq, sent: pages.length, got: got, err: '', ok: ok});
    }, 15);
  },
  send: function(h,p,c){ __sends.push(c); },
  version: function(){ return '0.21'; },
  // 0.9: the game's FF (-1 reads, 0 off, 1 on, 2 toggles; changes recorded as ff0/ff1/ff2), PAUSE GAME, and the playtest codes
  __ff: 0, ff: function(m){ if(m!==-1)__sends.push('ff'+m); if(m===0||m===1)this.__ff=m; else if(m===2)this.__ff=1-this.__ff; return this.__ff; },
  pauseGame: function(){ __sends.push('pause'); },
  __dev: false, devUnlocked: function(){ return this.__dev; }, devUsed: function(){ return !!window.__devUsed; },
  screenLook: function(){ return window.__look||0; }, panelFull: function(on){ (window.__full=window.__full||[]).push(on); },
  cardSave: function(ts, j){ if(window.__cardFail)return false; (window.__cards=window.__cards||{})[ts]=j; __sends.push('card'); return true; },
  cards: function(){ return JSON.stringify(Object.keys(window.__cards||{}).sort().reverse().map(function(k){return JSON.parse(__cards[k])})); },
  enemyNames: function(){ return window.__names||''; },
  railOn: function(){ return false; }, panelOn: function(){ return %s; },
  railGeom: function(w, aw, ah){ __geom.push([w, aw, ah]); }, railDrawer: function(on){ __drawer.push(on); },
  discName: function(){ return 'Koudelka (USA) (Disc 1).chd'; }, discSize: function(){ return 0; },
  discPick: function(){}, discRead: function(){ return 'ERR:test'; },
  // files/gen: window.__GEN = {dir, files: {path: text}} if a test sets it first (link_quiet_test.py: the kit's manifest)
  genDir: function(){ return (window.__GEN||{}).dir || '/data/user/0/com.jack.koudelka/files/gen'; },
  genHas: function(p){ return !!((window.__GEN||{}).files||{})[p]; },
  genRead: function(p){ return ((window.__GEN||{}).files||{})[p] || ''; }, genWrite: function(){ return 'ok'; }, genClear: function(){},
  exitLog: function(){ return 'ok'; }, exitLogClear: function(){}, exitLogShare: function(){},
  focusable: function(on){ (window.__focus=window.__focus||[]).push(on); }, beat: function(w){ (window.__beats=window.__beats||{})[w]=1; }, lastHang: function(){ return ''; },
  __st: [Date.now()-3600e3, 0, 0, 0],
  stateInfo: function(){ return JSON.stringify(this.__st); },
  stateThumb: function(n){ return (window.__thumbs||[])[n-1]||''; },
  stateSave: function(n){ var me=this; __sends.push('save'+n); setTimeout(function(){ me.__st[n-1]=Date.now(); onStateDone(n,true,'save'); },50); },
  stateLoad: function(n){ __sends.push('load'+n); setTimeout(function(){ onStateDone(n,true,'load'); },50); }
};
"""
