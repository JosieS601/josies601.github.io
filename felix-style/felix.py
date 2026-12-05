import sys
W,H=600,800
OR="#E8833A"; ORD="#C9642A"; CREAM="#FFF4E3"; DARK="#3B2A26"; HOOD="#8FAF96"; HOODD="#6F927A"; PHONE="#4A4F5A"

def tail(): return "M352,610 C430,640 520,600 540,500 C560,410 520,330 470,310 C500,380 480,450 440,500 C410,540 380,560 345,565 Z"
def tailtip(): return "M470,310 C515,325 548,370 552,420 L538,410 L526,424 L512,410 L498,422 L486,410 C488,375 484,340 470,310 Z"
def head(): return "M300,215 C360,215 395,250 405,300 C410,325 425,350 438,372 C405,380 380,392 360,412 C340,428 320,436 300,436 C280,436 260,428 240,412 C220,392 195,380 162,372 C175,350 190,325 195,300 C205,250 240,215 300,215 Z"
def muzzle(): return "M162,372 C195,380 220,392 240,412 C260,428 280,436 300,436 C320,436 340,428 360,412 C380,392 405,380 438,372 C410,372 380,360 352,345 C335,338 318,336 300,350 C282,336 265,338 248,345 C220,360 190,372 162,372 Z"
def earL(): return "M210,262 C200,210 192,165 182,118 C220,140 255,180 272,226 Z"
def earR(): return "M390,262 C400,210 408,165 418,118 C380,140 345,180 328,226 Z"
def earLin(): return "M220,250 C212,212 206,180 200,150 C225,170 245,195 258,228 Z"
def earRin(): return "M380,250 C388,212 394,180 400,150 C375,170 355,195 342,228 Z"
def earLtip(): return "M182,118 C186,138 190,152 194,165 C204,160 214,158 222,158 C210,144 196,130 182,118 Z"
def earRtip(): return "M418,118 C414,138 410,152 406,165 C396,160 386,158 378,158 C390,144 404,130 418,118 Z"
def body(): return "M222,440 C250,425 350,425 378,440 C400,452 410,480 412,520 L418,640 C420,655 410,662 395,662 L205,662 C190,662 180,655 182,640 L188,520 C190,480 200,452 222,440 Z"
def hood(): return "M215,445 C230,415 370,415 385,445 C365,432 340,428 300,428 C260,428 235,432 215,445 Z"
def pocket(): return "M240,575 L360,575 L372,630 L228,630 Z"
def armL(): return "M222,445 C195,460 180,500 176,560 L172,610 C172,620 200,622 202,610 L208,560 C210,520 215,495 225,480 Z"
def armR(): return "M378,445 C405,460 420,500 424,560 L428,610 C428,620 400,622 398,610 L392,560 C390,520 385,495 375,480 Z"
def legs(): return ["M240,660 L238,720 C238,735 285,735 288,720 L290,660 Z","M310,660 L312,720 C315,735 362,735 362,720 L360,660 Z"]
def paws(): return ["M172,606 C168,630 205,632 203,608 Z","M428,606 C432,630 395,632 397,608 Z"]
def band(): return "M232,440 C240,470 360,470 368,440"
def cups(): return [(228,452),(372,452)]

GEO=dict(
 head="M300,222 L392,282 L440,372 L300,438 L160,372 L208,282 Z",
 muzzle="M160,372 L300,438 L440,372 L352,346 L300,360 L248,346 Z",
 earL="M212,268 L182,112 L278,228 Z", earR="M388,268 L418,112 L322,228 Z",
 earLin="M222,252 L200,150 L258,230 Z", earRin="M378,252 L400,150 L342,230 Z",
 earLtip="M182,112 L193,170 L222,160 Z", earRtip="M418,112 L407,170 L378,160 Z",
 tail="M350,615 L500,585 L548,470 L478,300 L468,450 L420,540 Z", tailtip="M478,300 L548,470 L530,430 L470,395 Z",
 body="M220,440 L380,440 L412,662 L188,662 Z", armL="M220,442 L176,612 L204,614 L232,500 Z", armR="M380,442 L424,612 L396,614 L368,500 Z")
def build(st):
    g=GEO if st.get('geo') else {}
    F=lambda n,fn: g.get(n, fn())
    s=st; o=[]
    sw=s.get('sw',0); sc=s.get('stroke','none')
    def P(d,fill,extra=''):
        f=fill if s.get('fill',True) else 'none'
        o.append(f'<path d="{d}" fill="{f}" stroke="{sc}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')
    C=s['pal']
    bodyg=[]; o_body_start=len(o)
    P(F("tail",tail),C['or']); P(F("tailtip",tailtip),C['cream'])
    for d in legs(): P(d,C['dark'])
    P(F("body",body),C['hood']); P(hood(),C['hoodd'])
    P(pocket(),C['hoodd'] if s.get('pocketfill',True) else C['hood'])
    for d in paws(): P(d,C['dark'])
    P(F("armL",armL),C['hood']); P(F("armR",armR),C['hood'])
    o.append(f'<path d="M174,596 L204,598 M426,596 L396,598" stroke="{sc if sw else C["hoodd"]}" stroke-width="{max(sw,4)}" stroke-linecap="round"/>')
    # drawstrings
    o.append(f'<path d="M282,445 L278,510 M318,445 L322,510" stroke="{C["str"]}" stroke-width="{max(3,sw*0.8)}" stroke-linecap="round" fill="none"/>')
    o.append(f'<circle cx="278" cy="514" r="5" fill="{C["str"]}"/><circle cx="322" cy="514" r="5" fill="{C["str"]}"/>')
    # headphones around neck
    o.append(f'<path d="{band()}" stroke="{C["phone"]}" stroke-width="{12}" fill="none" stroke-linecap="round"/>')
    for x,y in cups(): o.append(f'<ellipse cx="{x}" cy="{y}" rx="20" ry="24" fill="{C["phone"]}" stroke="{sc}" stroke-width="{sw}"/><ellipse cx="{x}" cy="{y}" rx="9" ry="12" fill="{C["accent"]}"/>')
    body_svg="".join(o[o_body_start:]); del o[o_body_start:]
    o2=[]; oo=o; o=o2
    P(F("earL",earL),C['or']); P(F("earR",earR),C['or'])
    P(F("earLin",earLin),C['cream'],'stroke-width="0"') if False else o.append(f'<path d="{F("earLin",earLin)}" fill="{C["inear"]}"/><path d="{F("earRin",earRin)}" fill="{C["inear"]}"/>')
    o.append(f'<path d="{F("earLtip",earLtip)}" fill="{C["dark"]}"/><path d="{F("earRtip",earRtip)}" fill="{C["dark"]}"/>')
    P(F("head",head),C['or']); P(F("muzzle",muzzle),C['cream'])
    # re-stroke head outline above muzzle
    if sw: o.append(f'<path d="{F("head",head)}" fill="none" stroke="{sc}" stroke-width="{sw}" stroke-linejoin="round"/>')
    o.append(s['face'])
    head_svg="".join(o2)
    hs=s.get('headscale',1.0); bs=s.get('bodyscale',1.0); hdy=s.get('headdy',0); bdy=s.get('bodydy',0)
    return (f'<g transform="translate(0,{bdy}) translate(300,560) scale({bs}) translate(-300,-560)">{body_svg}</g>'
            f'<g transform="translate(0,{hdy}) translate(300,430) scale({hs}) translate(-300,-430)">{head_svg}</g>')

def face_dots(col="#2A1D1A", lid=True, blush=None, shine=False, big=False):
    r=13 if big else 9
    f=f'<ellipse cx="258" cy="318" rx="{r}" ry="{r*1.15:.0f}" fill="{col}"/><ellipse cx="342" cy="318" rx="{r}" ry="{r*1.15:.0f}" fill="{col}"/>'
    if shine: f+=f'<circle cx="{262}" cy="{312}" r="{r*0.38:.1f}" fill="#fff"/><circle cx="{346}" cy="{312}" r="{r*0.38:.1f}" fill="#fff"/>'
    if lid: f+=f'<path d="M247,296 C254,292 264,292 270,295 M330,295 C336,292 346,292 353,296" stroke="{col}" stroke-width="3.5" stroke-linecap="round" fill="none" opacity="0.85"/>'
    if blush: f+=f'<ellipse cx="232" cy="352" rx="17" ry="9" fill="{blush}" opacity="0.6"/><ellipse cx="368" cy="352" rx="17" ry="9" fill="{blush}" opacity="0.6"/>'
    f+=f'<path d="M290,362 C290,355 310,355 310,362 C310,370 300,374 300,374 C300,374 290,370 290,362 Z" fill="{col}"/>'
    f+=f'<path d="M288,388 C294,394 300,390 300,384 C300,390 306,394 312,388" stroke="{col}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
    return f

PAL=dict(or_=OR)
def pal(**k):
    p=dict(**{'or':OR,'cream':CREAM,'dark':DARK,'hood':HOOD,'hoodd':HOODD,'phone':PHONE,'accent':OR,'inear':"#F6D7C0",'str':CREAM}); p.update(k); return p

STY={}
STY['1']=dict(name="Flat Cartoon",pal=pal(),sw=5,stroke="#3B2A26",face=face_dots(),bg="#F3E9DC")
STY['2']=dict(name="Doodle Line",pal=pal(hood="#BFD8C4",hoodd="#BFD8C4",cream="#FFFFFF",inear="#FFFFFF",phone="#FFFFFF",accent="#E8833A",dark="#FFFFFF",str="#222"),sw=4,stroke="#222",
   face=face_dots("#222"),bg="#FFFFFF",wobble=True,pocketfill=False)
STY['3']=dict(name="Chibi Sticker",pal=pal(or_="#F08A3E",inear="#FFC9B5"),sw=6,stroke="#4A2E25",face=face_dots("#2A1D1A",lid=False,blush="#FF8F8F",shine=True,big=True),
   bg="#FDE8EC",headscale=1.45,headdy=95,bodyscale=0.8,bodydy=40,sticker=True)
STY['4']=dict(geo=True,name="Geometric Minimal",pal=pal(**{'or':"#E07A2F",'hood':"#7FA88A",'hoodd':"#5E8A6B",'cream':"#F7EFE2",'dark':"#2D2A32",'phone':"#2D2A32",'accent':"#F2C14E"}),sw=0,stroke="none",
   face='<circle cx="258" cy="318" r="9" fill="#2D2A32"/><circle cx="342" cy="318" r="9" fill="#2D2A32"/><path d="M288,358 L312,358 L300,374 Z" fill="#2D2A32"/>',bg="#EAE3D2")
STY['5']=dict(name="Crayon Storybook",pal=pal(**{'or':"#E58B4E",'hood':"#9DB89E",'hoodd':"#86A487"}),sw=3,stroke="#5A4036",face=face_dots("#3A2A24"),bg="#F6EFE0",crayon=True)
STY['6']=dict(sw0=1,name="Risograph 2-Color",pal=pal(**{'or':"#FF6C2F",'cream':"#F4EEE2",'dark':"#1F6F78",'hood':"#1F6F78",'hoodd':"#17565D",'phone':"#1F6F78",'accent':"#FF6C2F",'inear':"#FFB08F",'str':"#F4EEE2"}),
   sw=0,stroke="none",face=face_dots("#17565D",lid=True).replace('fill="#17565D"','fill="#17565D"'),bg="#F4EEE2",riso=True)

DEFS='''<defs>
<filter id="wob"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="7"/></filter>
<filter id="crayon"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="7" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5" result="d"/>
 <feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="2" seed="9" result="n2"/><feColorMatrix in="n2" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.7 1.45" result="m"/><feComposite in="d" in2="m" operator="in"/></filter>
<filter id="paper"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="3" seed="2"/><feColorMatrix values="0 0 0 0 0.5 0 0 0 0 0.42 0 0 0 0 0.3 0 0 0 0.10 0"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="1" seed="5" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.9 1.5" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>
<filter id="stk" x="-20%" y="-20%" width="140%" height="140%"><feMorphology in="SourceAlpha" operator="dilate" radius="14" result="dl"/><feFlood flood-color="#fff"/><feComposite in2="dl" operator="in" result="w"/>
 <feMorphology in="SourceAlpha" operator="dilate" radius="14" result="dl2"/><feOffset in="dl2" dx="0" dy="8" result="off"/><feFlood flood-color="#000" flood-opacity="0.18"/><feComposite in2="off" operator="in" result="sh"/>
 <feMerge><feMergeNode in="sh"/><feMergeNode in="w"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<pattern id="half" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="2.2" fill="#FF6C2F"/></pattern>
</defs>'''

def svg(k):
    s=STY[k]; s['pal']['or']=s['pal'].get('or_',s['pal']['or']) if 'or_' in s['pal'] else s['pal']['or']
    art=build(s); bg=f'<rect width="{W}" height="{H}" fill="{s["bg"]}"/>'
    shadow='<ellipse cx="300" cy="735" rx="150" ry="14" fill="#000" opacity="0.08"/>'
    if s.get('wobble'):
        body=f'<g filter="url(#wob)">{art}</g>'
    elif s.get('crayon'):
        body=f'<g filter="url(#crayon)">{art}</g>'
        bg+=f'<rect width="{W}" height="{H}" filter="url(#paper)"/>'
    elif s.get('sticker'):
        body=f'<g filter="url(#stk)">{art}</g>'; shadow=''
    elif s.get('riso'):
        s2=dict(s); s2['fill']=False; s2['sw']=3; s2['stroke']='#17565D'; s2['face']=''
        body=(f'<g filter="url(#grain)">{art}</g>'
              f'<g transform="translate(6,4)" opacity="0.8">{build(s2)}</g>')
        bg+='<circle cx="470" cy="170" r="90" fill="url(#half)" opacity="0.5"/>'
    else: body=art
    if k=='4': shadow='<rect x="160" y="728" width="280" height="10" rx="5" fill="#2D2A32" opacity="0.15"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{bg}{shadow}{body}</svg>'

out=sys.argv[1]
for k in STY: open(f"{out}/felix-{k}.svg","w").write(svg(k))
print("ok")
