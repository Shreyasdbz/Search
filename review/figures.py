"""Run from this directory with `uv run --no-project --with pillow python figures.py`."""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

def read(key):
    return Image.open(key+'.png').convert('RGBA')

def crop(key, height=490, pointer=False):
    img=read(key)
    top=326 if '/icons' in key else 88
    img=img.crop((0,top,img.width,min(img.height,top+height)))
    if pointer:
        # Metrics.strip = 52pt. NSWindow coordinates, at 2 pixels per point.
        x,y=28,2*(52+73)-88
        draw=ImageDraw.Draw(img)
        for radius,colour,weight in [(15,'#432f19',7),(14,'#ffb453',5)]:
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),outline=colour,width=weight)
    return img

def row(name,keys,height=490):
    imgs=[crop(key,height) for key in keys]
    out=Image.new('RGBA',(sum(i.width for i in imgs)+12*(len(imgs)-1),height))
    x=0
    for im in imgs:
        out.paste(im,(x,0))
        x+=im.width+12
    out.save(name+'.png')

def triplet(name, keys, height=490, folder='feature'):
    row(name,[folder+'/'+k for k in keys.split()],height)

def changed(a,b):
    diff=ImageChops.difference(read(a),read(b))
    return sum(max(px)>0 for px in diff.get_flattened_data())

for branch in ['control','fix']:
    for moment in ['held','released']:
        crop(branch+'/gutter-'+moment,365,moment=='held').save(branch+'-'+moment+'.png')
print('Gutter before pickup, differing pixels:',changed('control/gutter-start','fix/gutter-start'))
print('Two groups at rest, differing pixels:',changed('control/group-at-rest','fix/group-at-rest'))
triplet('change-direction','reverse-220 reverse-120 reverse-release',510,'fix')
triplet('reorder','within-start within within-released',430,'fix')
triplet('disabled','off-before off-after',370,'fix')
for key in ['folder-before-work','folder-into-work','copy-pin-to-folder']:
    triplet(key,f'{key}-before {key} {key}-after',585,'feature' if key.startswith('copy') else 'fix')
triplet('move','group-at-rest group-moving group-moving-released',560)
triplet('folded','folded-at-rest group-copy group-copy-released',450)
triplet('icons','icons-before icons-group icons-after',310)
triplet('option','dark-at-rest tab-copy-out tab-copy-out-released',565)
triplet('cancel','escape escape-released',565)
for key in ['ordinary','private']:
    triplet(key+'-drop',key+' '+key+'-after',480)
    im=read('feature/'+key)
    # Right of the floating label, across the usable width of the folder.
    blue=[y for y in range(104,350) if all(im.getpixel((x,y))[2]>200 and
              im.getpixel((x,y))[0]<100 for x in range(250,420))]
    print(key,'guide scanlines:',blue)
    assert bool(blue)==(key=='ordinary')
frames=[crop('feature/'+key,560).convert('RGB') for key in
        ['group-at-rest']+[f'move-frame-{i}' for i in range(1,13)]+['group-moving-settling']+
        [f'settle-frame-{i}' for i in range(1,7)]+['group-moving-released']]
frames[0].save('move.gif',save_all=True,append_images=frames[1:],loop=0,
               duration=[1100]+[150]*11+[900]+[125]*7+[1500])
print('Two groups at rest on feature, differing pixels:',changed('control/group-at-rest','feature/group-at-rest'))
def stack(name, keys):
    imgs=[read(k) for k in keys]
    w,h=imgs[0].size
    out=Image.new('RGB',(w,h*3+24),'#292929')
    for n,im in enumerate(imgs):
        out.paste(im,(0,n*(h+12)),im)
    out.crop((170,0,1840,out.height)).save(name+'.png')
stack('strip',['feature/'+k for k in ['strip-before','top-group-copy','strip-released']])
