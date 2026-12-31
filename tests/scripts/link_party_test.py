#!/usr/bin/env python3
"""PARTY and SKILLS on Link's page (0.15: SKILLS is a strip under the party's cards; until 0.14 it was a tab), with a made-up kit and real touches.
  python3 link_party_test.py [device ...]   at link_kit.py's shapes, with one, two and three in the party: every line and picture inside its card, clear of the
      gold frame, and none over the next, the strip 44 px high and clear of the cards; a tap on it opens SKILLS, the PARTY tab leads back; four tabs
  python3 link_party_test.py rules          the spells that are learned and no others; what stays: a fight and after it, another tab and back, a restart, 0.14's saved SKILLS tab, the level-up page"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
TABS = ['PARTY', 'ITEMS', 'MAP', 'STORY', 'FF']
# the rows of the fight's own list, by their places among the 15 names Link reads: a spell still to be learned has the bit of its row set (RAM-MAP, "Which spells are learned"; kd_spells_test.py asks the game)
LIST = [0, 10, 11, 12, 13, 9, 14, 1, 2, 4, 7, 5, 6, 3, 8]
MAG = "()=>[...document.querySelectorAll('#main .training')].map(c=>[...c.querySelectorAll('.mag .skc')].map(e=>e.querySelector('[data-t]').dataset.t.replace(/\\u00a0/g,' ').trim()))"
# what is wrong with the cards on the page: a line, a picture or a skill out of its card or on its frame (3 of Link's pixels), a line over the next; and
# where the cards and the strip are
CARDS = """()=>{const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]},m=document.getElementById('main'),q=s=>[...m.querySelectorAll(s)],bad=[],n=e=>e.dataset.t||e.className,u=parseFloat(document.documentElement.style.fontSize),f=2.9*u;
 q('.card').forEach((c,i)=>{const b=R(c);c.querySelectorAll('[data-t],.tarot,.face,.bar,.ic,.skc').forEach(e=>{const r=R(e);if(r[2]>r[0]&&(r[0]<b[0]+f||r[1]<b[1]+f||r[2]>b[2]-f||r[3]>b[3]-f))bad.push('card '+(i+1)+': '+n(e)+' is '+(Math.min(r[0]-b[0],r[1]-b[1],b[2]-r[2],b[3]-r[3])/u).toFixed(1)+' from the edge')});
  const l=[...c.querySelector('.col').children].map(R);for(let k=1;k<l.length;k++)if(l[k][1]<l[k-1][3]-.6)bad.push('card '+(i+1)+': line '+(k+1)+' over the one above by '+(l[k-1][3]-l[k][1]).toFixed(1))});
 return {bad,main:R(m),cards:q('.card').map(R),strip:q('.skbtn').map(R)[0]||null,bot:R(document.getElementById('bot')),pics:q('.tarot').map(e=>Math.round(e.getBoundingClientRect().height/u)),high:q('.card').map(e=>Math.round(e.getBoundingClientRect().height/u))}}"""
LIT = "()=>[...document.querySelectorAll('#bot .btn.on:not(.ff)')].map(e=>e.querySelector('[data-t]').dataset.t+(e.classList.contains('back')?' <':''))"
POINTER = "()=>{const e=document.querySelector('#bot .btn.on:not(.ff)');if(!e)return null;const c=getComputedStyle(e,':before');return [parseFloat(c.borderLeftWidth)>0&&c.borderLeftColor==='rgb(255, 89, 56)',parseFloat(c.borderRightWidth)>0&&c.borderRightColor==='rgb(255, 89, 56)']}"


def shapes(b, R, kit, dev):
    p = Link(b, R, dev, kit, errs, wait=700)
    if p.panel: p.E('railToggle()'); p.wait(500)
    party, skills, went, info = [], [], [], ''
    for n in (3, 2, 1):
        p.poke(R.G + 0x1FB, n, 1); p.wait(350); g = p.E(CARDS); s = g['strip']; tag = '%d in the party: ' % n
        party += [tag + x for x in g['bad'] + p.clipped('#main') + p.over('#main')]
        if len(g['cards']) != n: party.append(tag + '%d cards' % len(g['cards']))
        if not s: party.append(tag + 'no strip'); continue
        if s[3] - s[1] < 43.4: party.append(tag + 'the strip is %.1f px high' % (s[3] - s[1]))
        if s[1] < g['cards'][-1][3] - .6 or s[3] > g['main'][3] + .6 or g['main'][3] > g['bot'][1] + .6: party.append(tag + 'the strip runs into the cards or the tabs')
        if abs(s[0] - g['cards'][0][0]) > .6 or abs(s[2] - g['cards'][0][2]) > .6: party.append(tag + 'the strip isn\'t as wide as the cards')
        if n == 3: info = 'cards %d high, their pictures %d, the strip %.0f px' % (g['high'][0], g['pics'][0], s[3] - s[1])
        p.tapat(s[0] + 8 if n == 2 else s[2] - 8 if n == 1 else (s[0] + s[2]) / 2, (s[1] + s[3]) / 2); p.wait(350); k = p.E(CARDS)   # its middle, its left end, its right end
        if (p.E('tab'), p.E("document.querySelectorAll('#main .training').length"), p.E(LIT), p.E(POINTER)) != ('skills', n, ['PARTY <'], [False, True]): went.append((tag, p.E('tab'), p.E(LIT), p.E(POINTER)))
        skills += [tag + x for x in k['bad'] + p.clipped('#main') + p.over('#main')]
        if k['strip'] or k['main'][3] > k['bot'][1] + .6: skills.append(tag + 'the page of skills')
        p.tap('#bot .btn:nth-child(1)')
        if (p.E('tab'), p.E("document.querySelectorAll('#main .summary').length"), p.E(LIT), p.E(POINTER)) != ('party', n, ['PARTY'], [True, False]): went.append((tag + 'back', p.E('tab'), p.E(LIT), p.E(POINTER)))
    p.tap('#main .summary'); d = p.said('#pop'); ok = p.seen('#pop.show') and 'EXP' in d; p.tap('#popin')
    check('%s: PARTY with three, two and one (%s)' % (dev, info), not party, party[:6]); check(dev + ': SKILLS whole, with every spell learned', not skills, skills[:6])
    check(dev + ': the strip opens SKILLS, its tab leads back', not went, went[:3]); check(dev + ': four tabs and FF, whole; a card still opens its details', p.words('#bot') == TABS and not p.clipped('#bot') and ok, (p.words('#bot'), p.clipped('#bot'), ok)); p.close()


def rules(b, R, kit):
    p = Link(b, R, 'duo-bottom', kit, errs, wait=700); tabs = lambda n: p.tap('#bot .btn:nth-child(%d)' % n)
    names = [''.join(chr(c) for c in bytes(R.b[0xAEBFE + k * 0x8C:0xAEBFE + k * 0x8C + 16]).split(b'\0')[0]).replace('_', ' ') for k in range(15)]
    p.tap('#main .skbtn', wait=700); check('SKILLS: the 15 spells by the game\'s own names', p.E('spellNames') == names and len(names[0]) > 2, p.E('spellNames'))
    # every save kept for testing is from the end of the game, where nothing is left to learn (the word is 0): so an early party's word is put there
    short = p.E('spellNames.map(spellAbbr)')
    def left(v): p.poke(R.G + 0x1F9, v, 2); p.wait(420); return p.E(MAG)
    def want(v): return [[short[k] for k in range(15) if not v >> LIST.index(k) & 1]] * 3
    a = left(0x7E); check('SKILLS early in the game: the nine spells everybody starts with, for each of the three', a == want(0x7E) and [len(x) for x in a] == [9, 9, 9] and a[0] == short[:9], (a, want(0x7E)))
    bad = [b for b in range(15) if left(1 << b) != want(1 << b)]; check('SKILLS with one still to be learned: all but that one, each of the 15 in turn', not bad, 'bits %s' % bad)
    a = left(0x7FFF); check('SKILLS with none learned says so', a == [[]] * 3 and p.said('#main').count('No spells learned yet') == 3, a); a = left(0); check('SKILLS with all learned: the 15', a == [short] * 3, a)
    p.poke(R.A + 0x368, 2); p.wait(500); a = p.E("!!document.getElementById('bat')"), p.words('#bot'); p.poke(R.A + 0x368, 1); p.wait(500)
    check('a fight takes the page, and SKILLS is back after it', a == (True, ['FF']) and p.E('tab') == 'skills' and p.seen('#main .training'), (a, p.E('tab')))
    tabs(2); a = p.E('tab'), p.E(LIT); tabs(1); check('another tab and back: PARTY\'s cards', a == ('items', ['ITEMS']) and p.E('tab') == 'party' and p.seen('#main .summary') and p.seen('#main .skbtn'), a)
    p.tap('#main .summary'); a = p.seen('#pop.show'); p.E("setTab('skills')"); p.wait(200); check('a sheet left open shuts when SKILLS opens', a and not p.seen('#pop.show'))
    a = p.E("localStorage.getItem('kd_tab')"); p.pg.reload(); p.wait(1000); check('not kept over a restart: Link starts at the cards', a == 'party' and p.E('tab') == 'party' and p.seen('#main .summary'), (a, p.E('tab')))
    # the level-up page (A+0x358 -> an object with +0x3E0 set): its card and its panel, no strip
    z = next(q for q in range(0x1F0000, 0x10000, -0x400) if not any(R.b[q:q + 0x400])); u = 0x80000000 + z
    p.poke(u + 0x3E0, 1); p.poke(u + 0x300, 4); p.poke(0x800B4D5C, 0); p.poke(R.A + 0x358, u); p.wait(700); a = p.seen('#main .lvup'), p.seen('#main .summary'), p.seen('#main .skbtn'), p.E(CARDS)['bad']
    p.poke(R.A + 0x358, 0); p.wait(500); check('the level-up page: its card and its panel, no strip; after it the strip is back', a == (True, True, False, []) and p.seen('#main .skbtn'), a); p.close()
    p = Link(b, R, 'duo-bottom', kit, errs, wait=700, store={'kd_tab': 'skills'}); check('0.14 left on its SKILLS tab: PARTY', p.E('tab') == 'party' and p.seen('#main .summary') and p.E(LIT) == ['PARTY'], p.E('tab')); p.close()


def main():
    R = Ram('field').play(); R.put(R.G + 0x1F9, 0, 2); kit = make_kit(); what = sys.argv[1:] or list(DEVICES) + ['rules']   # every spell learned: the fullest page
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files'])
        for w in what: rules(b, R, kit) if w == 'rules' else shapes(b, R, kit, w)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
