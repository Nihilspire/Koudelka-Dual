/* The menu's letters: a 5 x 7 pixel font drawn here, in code (Koudelka Dual 0.2). No game art ships in the APK, so this
   takes the place of the game-font atlas Xenogears Dual's menu used (its link/font.js + xgfont.js) with the same API:
   GL (a letter's cell), FONT (one atlas per colour, PNG data URLs), COLORS, fontReady, cm() and T(). The atlas keeps that
   layout, 128 x 120 with 8 x 8 cells, so CardView (RetroAchievements' cards, which get FONT.w) finds every letter where it
   looked before. Each glyph is 8 rows of 5 bits (bit 4 the left column), two hex digits a row; row 6 is the baseline and
   row 7 holds descenders. Letters are white fading to grey down the cell, with a dark shadow one pixel right and down. */
var GL={},FONT={};
(function(){var s='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz/.';for(var i=0;i<s.length;i++)GL[s[i]]=[i%16,i>>4];
 GL['%']=[2,12];GL['+']=[3,12];GL['-']=[4,12];GL['!']=[5,12];GL[':']=[12,13];GL["'"]=[13,13];GL[',']=[14,13];GL['(']=[0,14];GL[')']=[1,14];GL['&']=[2,14];GL['?']=[3,14];GL['*']=[4,14];GL['"']=[5,14];GL['#']=[6,14];GL['<']=[7,14];GL['>']=[8,14];GL['[']=[9,14];GL[']']=[10,14];GL['=']=[11,14];})();
var GLYPH={
 '0':'0e11131519110e00','1':'040c040404040e00','2':'0e11010204081f00','3':'1f02040201110e00','4':'02060a121f020200',
 '5':'1f101e0101110e00','6':'0608101e11110e00','7':'1f01020408080800','8':'0e11110e11110e00','9':'0e11110f01020c00',
 A:'0e11111f11111100',B:'1e11111e11111e00',C:'0e11101010110e00',D:'1c12111111121c00',E:'1f10101e10101f00',F:'1f10101e10101000',
 G:'0e11101711110f00',H:'1111111f11111100',I:'0e04040404040e00',J:'0702020202120c00',K:'1112141814121100',L:'1010101010101f00',
 M:'111b151511111100',N:'1111191513111100',O:'0e11111111110e00',P:'1e11111e10101000',Q:'0e11111115120d00',R:'1e11111e14121100',
 S:'0f10100e01011e00',T:'1f04040404040400',U:'1111111111110e00',V:'11111111110a0400',W:'1111111515150a00',X:'11110a040a111100',
 Y:'1111110a04040400',Z:'1f01020408101f00',
 a:'00000e010f110f00',b:'1010161911111e00',c:'00000e1010110e00',d:'01010d1311110f00',e:'00000e111f100e00',f:'0609081c08080800',
 g:'00000f11110f010e',h:'1010161911111100',i:'04000c0404040e00',j:'020006020202120c',k:'1010121418141200',l:'0c04040404040e00',
 m:'00001a1515111100',n:'0000161911111100',o:'00000e1111110e00',p:'00001e11111e1010',q:'00000f11110f0101',r:'0000161910101000',
 s:'00000f100e011e00',t:'08081c0808090600',u:'0000111111130d00',v:'00001111110a0400',w:'0000111115150a00',x:'0000110a040a1100',
 y:'00001111110f010e',z:'00001f0204081f00',
 '/':'0101020408101000','.':'00000000000c0c00','%':'1819020408130300','+':'0004041f04040000','-':'0000001f00000000',
 '!':'0404040404000400',':':'000c0c000c0c0000',"'":'0404080000000000',',':'00000000000c0408','(':'0204080808040200',
 ')':'0804020202040800','&':'0c12140815120d00','?':'0e11010204000400','*':'0004150e15040000','"':'0a0a0a0000000000',
 '#':'0a0a1f0a1f0a0a00','<':'0204081008040200','>':'0804020102040800','[':'0e08080808080e00',']':'0e02020202020e00',
 '=':'00001f001f000000'};
var COLORS={w:null,y:'#ffd866',c:'#7fd8ff',r:'#ff6a5a',g:'#8a8a9a',n:'#9cf58a',o:'#e0a878',k:'#2a1d08'};   /* k: dark letters on the gold of a chosen choice */
var fontReady=false;
(function(){
 var base=document.createElement('canvas');base.width=128;base.height=120;var b=base.getContext('2d');
 function on(g,r,x){return (parseInt(g.substr(r*2,2),16)>>(4-x))&1}
 Object.keys(GLYPH).forEach(function(ch){var g=GLYPH[ch],at=GL[ch];if(!at||g.length!==16)return;
  var ox=at[0]*8+1,oy=at[1]*8,r,x;
  b.fillStyle='#0c0a14';for(r=0;r<8;r++)for(x=0;x<5;x++)if(on(g,r,x)&&r<7)b.fillRect(ox+x+1,oy+r+1,1,1);   /* shadow first */
  for(r=0;r<8;r++)for(x=0;x<5;x++)if(on(g,r,x)){var v=255-r*14;b.fillStyle='rgb('+v+','+v+','+v+')';b.fillRect(ox+x,oy+r,1,1)}});
 Object.keys(COLORS).forEach(function(k){var c=document.createElement('canvas');c.width=128;c.height=120;var x=c.getContext('2d');
  x.drawImage(base,0,0);if(COLORS[k]){x.globalCompositeOperation='multiply';x.fillStyle=COLORS[k];x.fillRect(0,0,128,120);x.globalCompositeOperation='destination-in';x.drawImage(base,0,0)}
  FONT[k]=c.toDataURL()});
 var st=document.createElement('style');st.textContent=Object.keys(FONT).map(function(k){return '.f'+k+' .g{background-image:url('+FONT[k]+')}'}).join('');
 (document.head||document.documentElement).appendChild(st);fontReady=true})();
/* thousands commas */
function cm(n){return n==null?'-':String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',')}
/* text in the menu's font: one span per letter, in colour col (see COLORS) */
function T(s,col){s=String(s);var h='<span class="t f'+(col||'w')+'">';for(var i=0;i<s.length;i++){var g=GL[s[i]];
 h+=g?'<i class="g" style="background-position:-'+g[0]*8+'rem -'+g[1]*8+'rem"></i>':'<i class="g" style="background:none"></i>'}return h+'</span>'}
