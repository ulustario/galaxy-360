#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent source formula and exact original frame log oracle, no GPU claim."""
import argparse,math,re
from pathlib import Path
MARKER='GALAXY_PREPARE_FRAME_HOST PASS actual phase2 wait30 appear18 progress44 percent, 20 window quads and 21 glyphs, source textures3 freed3, phase0 outro55 no draw, no title'
def require(v):
 if not v:raise ValueError('Prepare frame oracle mismatch')
def near(a,b,t=.0008):return math.isfinite(a) and abs(a-b)<=t
def check(log):
 require(MARKER in log and 'GALAXY_NATIVE_GAME_SYSTEM_PREPARE_HOST PASS' in log and 'GALAXY_AUDIO_CLOCK_JOIN PASS' in log)
 shown=.5*(1-.88**18);require(int(shown*100+.0001)==44)
 n=0;x=shown
 while x<1:x=min(1,x+(1-x)*.25+.01);n+=1
 require(n+45==55 and 'PREP_CLOSE steps=55 dead=1 holding=0 sharp=1,1' in log)
 def exact(prefix,values):require([l.strip() for l in log.splitlines() if l.strip().startswith(prefix)]==values)
 exact('PREP_FRAME ',['PREP_FRAME 1 passes=3 items=22 vertices=2240 indices=120 instance_rows=63','PREP_FRAME 2 passes=2 items=0 vertices=0 indices=0 instance_rows=0'])
 exact('PREP_PASS ',['PREP_PASS 0 kind=1 first=0 count=0 clear=5','PREP_PASS 1 kind=0 first=0 count=22 clear=0','PREP_PASS 2 kind=10 first=0 count=0 clear=0','PREP_PASS 0 kind=1 first=0 count=0 clear=5','PREP_PASS 1 kind=10 first=0 count=0 clear=0'])
 exact('PREP_TEXTURE ',['PREP_TEXTURE 1 3 2 88 id=1122334455667788 layout=0','PREP_TEXTURE 2 16 8 576 id=1020304050607081 layout=0','PREP_TEXTURE 3 3 2 88 id=1122334455667788 layout=0'])
 exact('PREP_PIPE ',['PREP_PIPE 1 6a6515b720571d3d 7230324e0d89e0a6 state=00020151 stride=28 input=1','PREP_PIPE 2 8000000000000056 8000000000000036 state=00020151 stride=48 input=0'])
 exact('PREP_TABLE ',[f'PREP_TABLE {i+1} tex={id} wrap=0,0 lin=1,1' for i,id in enumerate((1,1,1,1,2,3,3,3,3,2))])
 # Actual text is the stock Nebula localization fallback and formatted phase progress.
 for name,text in [('RpTitle','Preparing graphics'),('RpPercent','44%')]:
  require(f'PREP_TEXT {name} len={len(text)}: '+''.join(f'{ord(c):04x},' for c in text) in log)
 items=[];quad=0;expected_vertices=[];expected_glyphs=[];expected_rows=[];expected_eyes=[]
 height=26+21*.52+22+8+12+15.5*.52+26
 for i in range(22):
  glyph=i in (10,21);g,q=divmod(quad,5)
  table=(5 if i==10 else 10) if glyph else 2*g+1+(q>0) if g<2 else 6+2*(g-2)+(q>0)
  if glyph:
   count=18 if i==10 else 3;at=0 if i==10 else 54;size=21 if i==10 else 15.5
   items.append(f'PREP_ITEM {i} pipe=2 tex={table} flag=128 mesh=3 ring={at}:{count} first=0 count=6')
   # NFNT fixture cell6, glyph ? width5, bearing -1, advance6, linefeed7, ascent1.
   xs=size*(24.3/33)/6;spacing=size*.045;total=count*6*xs+(count-1)*spacing
   for j in range(count):
    start=-total/2-xs+j*(6*xs+spacing);top=-(7*size/6+.12*size)/2+size/6
    expected_glyphs.append((start,top,start+5*xs,top+size,.0625,.125,.375,.875))
   expected_rows.extend(((0,0,0,0),(1,1,1,1),(0,0,0,0)))
   expected_eyes.append((0,23.98 if i==10 else -27.235,0,.75,-1,1));continue
  items.append(f'PREP_ITEM {i} pipe=1 tex={table} flag=3 mesh=28 ring={quad*112}:4 first={quad*6} count=6')
  w=360 if g<2 else 1728 if g==2 else 1728*shown;h=height if g<2 else 48;l,t=-w/2,-h/2;r,b=-l,-t
  il,ir,top,bot=(1,2,3,4) if g<2 else (0,0,0,0);boxes=((l+3-il,t+2-top,r-3+ir,b-2+bot),(l,t,r-3,t+2),(r-3,t,r,b-2),(l+3,b-2,r,b),(l,t+2,l+3,b));u=(w-3)/3;v=(h-2)/2
  uv=(((0,0),(1,0),(1,1),(0,1)),((0,0),(u,0),(u,1),(0,1)),((1,0),(0,0),(0,v),(1,v)),((u,1),(0,1),(0,0),(u,0)),((0,v),(1,v),(1,0),(0,0)))[q]
  x0,y0,x1,y1=boxes[q]
  for (x,y),(a,b) in zip(((x0,y0),(x1,y0),(x1,y1),(x0,y1)),uv):expected_vertices.append((x,y,0,a,b,0))
  col=(0,0,0) if g<2 else tuple(v/255 for v in ((203,214,235) if g==2 else (111,166,234)))
  expected_rows.extend(((1,0,0,0),(0,1,0,0),(*col,0),(*((1,1,1) if g<2 else col),1)))
  expected_eyes.append((4.5 if g==0 else .75*(-144+144*shown) if g==3 else 0,-6 if g==0 else 0 if g==1 else -6.43,0,.75 if g<2 else .125,-1 if g<2 else -1/6,1));quad+=1
 exact('PREP_ITEM ',items)
 def values(pattern,expected):
  actual=re.findall(pattern,log,re.M);require(len(actual)==len(expected));require(all(len(a)==len(b) and all(near(float(x),y) for x,y in zip(a,b)) for a,b in zip(actual,expected)))
 F=r'(-?\d+\.\d+)';values(r'^  PREP_VERT '+','.join([F]*3)+r' uv='+','.join([F]*2)+r' matrix=(\d+)$',expected_vertices)
 values(r'^  PREP_GLYPH '+','.join([F]*4)+r' uv='+','.join([F]*4)+r' color=4a5274ff$',expected_glyphs)
 values(r'^  PREP_ROW '+','.join([F]*4)+r'$',expected_rows)
 values(r'^  PREP_EYE '+','.join([F]*3)+r' scale '+','.join([F]*3)+r'$',expected_eyes)
 require(len(expected_vertices)==80 and len(expected_glyphs)==21 and len(expected_rows)==86)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('log',type=Path);a=p.parse_args();log=a.log.read_text();check(log)
 for old,new in (('progress44 percent','progress45 percent'),('ring=0:18','ring=0:17'),('id=1122334455667788','id=1122334455667789'),('PREP_VERT -178.0000','PREP_VERT -179.0000'),('PREP_ROW 0.7961','PREP_ROW 0.7000'),('PREP_GLYPH -149.7825','PREP_GLYPH -150.7825'),('PREP_CLOSE steps=55','PREP_CLOSE steps=54')):
  require(old in log)
  try:check(log.replace(old,new,1))
  except ValueError:pass
  else:raise ValueError('Negative accepted: '+old)
 print('GALAXY_PREPARE_FRAME_INDEPENDENT_HOST_ORACLE PASS 80 vertices 21 glyphs 86 constant rows 22 transforms negative=7')
if __name__=='__main__':main()
