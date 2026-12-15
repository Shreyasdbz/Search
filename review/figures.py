from PIL import Image, ImageDraw, ImageFont, ImageChops
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
def read(name):
    return Image.open(name+'.png').convert('RGBA')
def diff(a,b):
    assert a.size == b.size
    return sum(any(p) for p in ImageChops.difference(a,b).get_flattened_data())
def pair(name):
    return [read('head/'+name+'-'+state) for state in ('off','on')]
base=read('base/group-at-rest')
print('main vs default:',diff(base,read('head/default')))
assert diff(base,read('head/default')) == 0
for name in ('plain','icons','folded','light','dark','roomy','split','folded-active'):
    a,b=pair(name)
    print(name, 'changed pixels:',diff(a,b))
    if name=='folded':
        assert diff(a.crop((0,104,464,200)),b.crop((0,104,464,200)))==0
        continue
    if name in ('plain','icons'):
        assert diff(a,b)==0
        continue
    x=300
    wash=b.getpixel((x,110))
    def end(im):
        return next(y for y in range(150,360) if im.getpixel((x,y))==im.getpixel((x,30)))
    i,j=end(a),end(b)
    print('  wash edge:',i,'->',j)
    assert j-i==8 and all(b.getpixel((x,y))==wash for y in range(i,j))
    if name in ('light','dark'):
        assert all(b.getpixel((x,244))==wash for x in range(436,444))
        assert b.getpixel((435,244))!=wash and b.getpixel((444,244))!=wash
        assert diff(a.crop((0,284,464,600)),b.crop((0,292,464,608)))==0
dark=pair('dark')[1]
swipe=read('head/swipe')
delta=diff(dark.crop((20,104,444,280)),swipe.crop((4,104,428,280)))
print('swipe vs live (16 px horizontal translation, group crop):',delta)
assert delta==0
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',23)
def plate(rows,file):
    canvas=Image.new('RGB',(968,64+len(rows)*264),'#e8ebee')
    draw=ImageDraw.Draw(canvas)
    for k,title in enumerate(['Before  /  Off','After  /  On']):
        x=14+k*476
        draw.text((x+8,19),title,font=font,fill='#1d2731')
        for r,images in enumerate(rows):
            start=80 if file=='comparison' else (94,80,92)[r]
            canvas.paste(images[k].crop((0,start,464,start+252)),(x,64+264*r))
    canvas.save(file+'.png')
plate([pair('dark'),pair('light')],'comparison')
plate([pair('roomy'),pair('split'),pair('folded-active')],'more')
read('head/settings-on').crop((0,0,1440,332)).save('setting.png')
