"""Rebuild the plates from AppKit PNGs. No resizing or recoloring."""
from pathlib import Path
import os
from PIL import Image, ImageChops, ImageDraw, ImageFont

os.chdir(Path(__file__).parent)

def read(name):
    return Image.open(name + '.png').convert('RGBA')

def changed(a, b):
    assert a.size == b.size
    return sum(any(pixel) for pixel in ImageChops.difference(a,b).get_flattened_data())

def compare(label, a, b):
    n = changed(a,b)
    print(f'{label}: {n} / {a.width*a.height} changed pixels')
    assert n == 0

for suffix in ['', '-dark']:
    compare('Upstream vs default'+suffix, read('base/default'+suffix), read('head/default'+suffix))
compare('All four cleared', read('head/default'), read('head/cleared'))
compare('Nested override cleared', read('head/inherited'), read('head/reset'))
for mode, suffix in [('colors',''), ('dark','-dark')]:
    before, after = read('head/default'+suffix), read('head/'+mode)
    print(mode, 'changed bounds:', ImageChops.difference(before, after).getbbox(alpha_only=False))
    # Read down the empty right side of every folder, including the 2pt
    # gaps between its rows. Nothing below or above the folders should move.
    for top, end in [(104,280),(284,400),(404,520),(524,640)]:
        colors = {after.getpixel((356,y)) for y in range(top,end)}
        assert len(colors) == 1 and before.getpixel((356,top)) not in colors
        assert after.getpixel((356,end)) == before.getpixel((356,end))
        print(' ', top, end, next(iter(colors)))
    for box in [(0,0,464,104),(0,640,464,928)]:
        compare(f'{mode} outside {box}',before.crop(box),after.crop(box))
compare('Swipe, after compensating for 8 pt horizontal movement',
        read('head/dark').crop((20,104,444,640)),read('head/swipe').crop((4,104,428,640)))

def font(size, bold=True):
    family='Arial Bold' if bold else 'Arial'
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+family+'.ttf',size)

def columns(name, pictures, box):
    width,height=box[2]-box[0], box[3]-box[1]
    canvas=Image.new('RGB',((width+14)*len(pictures)+14, height+78),'#e9edf1')
    draw=ImageDraw.Draw(canvas)
    for i,(label,path) in enumerate(pictures):
        x=14+(width+14)*i
        draw.text((x+10,18),label,font=font(24),fill='#18212a')
        canvas.paste(read(path).crop(box),(x,64))
    canvas.save(name+'.png')

columns('comparison',[('Before · main','base/default'),('After · light','head/colors'),('After · dark','head/dark')],(0,84,464,658))
columns('nested',[('1   Weekend · None','head/inherited'),('2   Weekend · Violet','head/override'),('3   Weekend · None','head/reset')],(0,84,464,404))
columns('fold',[('Active pin inside Travel','head/folded-active'),('Active tab outside Travel','head/folded')],(0,84,464,339))

# Connect the actual visible rows to the folder that supplies each color.
canvas=Image.new('RGB',(1000,352),'white')
canvas.paste(read('head/override').crop((0,76,464,404)),(0,12))
draw=ImageDraw.Draw(canvas)
for top,end,label,note,ink in [
    (104,160,'Travel · Green','Saved on the outer folder.','#18774c'),
    (164,280,'Weekend · Violet','Applies to Weekend and Museum map.','#7846ba'),
    (284,400,'Travel · Green','Resumes for Timetable and Tickets.','#18774c')]:
    a,b=top-64,end-64
    y=(a+b)//2
    draw.line([(458,a+3),(471,a+3),(471,b-3),(458,b-3)],fill=ink,width=3)
    draw.line([(471,y),(503,y)],fill=ink,width=3)
    draw.text((523,y-26),label,font=font(24),fill=ink)
    draw.text((523,y+5),note,font=font(21,False),fill='#374454')
canvas.save('ownership.png')
