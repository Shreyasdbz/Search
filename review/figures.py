"""Run in a folder containing the unedited base/ and feature/ PNGs."""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

def read(name, build="feature"):
    return Image.open(Path(build) / (name + ".png")).convert("RGBA")

def crop(name, height, top=88):
    image = read(name)
    assert top + height <= image.height
    return image.crop((0, top, image.width, top + height))

def font(size, bold=False):
    name = "Arial Bold.ttf" if bold else "Arial.ttf"
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/" + name, size)

ink, secondary = "#19283a", "#49617b"
blue, green = "#1168ba", "#147548"
def row(name, stages, height, top=88):
    shots = [crop(k, height, top) for k, _ in stages]
    w = shots[0].width
    gap = 16
    sheet = Image.new("RGB", (len(shots)*(w+gap)+gap, height+84), "#eef2f6")
    draw = ImageDraw.Draw(sheet)
    for i, (shot, (_, label)) in enumerate(zip(shots, stages)):
        x = gap + i*(w+gap)
        draw.text((x+4, 32), label, fill=ink, font=font(26, True), anchor="lm")
        sheet.paste(shot, (x, 66), shot)
    sheet.save(name + ".png")

row("move", [("group-at-rest","1   Pick up Travel"), ("group-moving","2   Aim below Museum"),
             ("group-moving-released","3   Release")], 560)
row("folded", [("folded-at-rest","1   Fold Travel"), ("group-copy","2   Option-drag above Weekend"),
               ("group-copy-released","3   Release")], 470)
row("option", [("dark-at-rest","1   Start on Tickets"), ("tab-copy-out","2   Option-drag below Notes"),
               ("tab-copy-out-released","3   Release")], 566)
row("cancel", [("escape","Same destination"), ("escape-released","Escape, then release")], 566)
row("copy-pin", [("copy-pin-to-folder-before","1   Start on three"), ("copy-pin-to-folder","2   Option-drag onto Docs"),
                 ("copy-pin-to-folder-after","3   Release")], 510)
row("icons", [("icons-before","Start"), ("icons-group","Hold"), ("icons-after","Drop")], 432, top=324)

base = read("group-at-rest","base")
head = read("group-at-rest")
assert base.size == head.size
diff = ImageChops.difference(base, head)
changed = sum(max(pixel) != 0 for pixel in diff.get_flattened_data())
print(f"Two groups before pickup: {changed:,} of {base.width*base.height:,} RGBA pixels differ ({base.width} x {base.height}).")
for key in ("ordinary","private"):
    row(key+"-drop", [(key, "Over Work"), (key+"-after","After release")], 490)
    im = read(key)
    # Horizontal run on the right of the floating label, in listed rows.
    lines = [y for y in range(104,350) if all(im.getpixel((x,y))[2]>200 and
             im.getpixel((x,y))[0]<100 for x in range(250,420))]
    print(f"{key}: {len(lines)} blue scanlines, y={lines} px")
    assert bool(lines) == (key == "ordinary")

frames = [crop(k,560).convert("RGB") for k in ["group-at-rest"]+
          [f"move-frame-{i}" for i in range(1,13)]+["group-moving-settling"]+
          [f"settle-frame-{i}" for i in range(1,7)]+["group-moving-released"]]
frames[0].save("move.gif", save_all=True, append_images=frames[1:], loop=0,
               duration=[1100]+[150]*11+[900]+[125]*7+[1500])

strip = Image.new("RGB", (1670, 3*104+24), "#eef2f6")
for n,key in enumerate(["strip-before","top-group-copy","strip-released"]):
    image = read(key).crop((170,0,1840,104))
    backing = Image.new("RGB",image.size,"white")
    backing.paste(image,mask=image)
    strip.paste(backing,(0,116*n))
strip.save("strip.png")

# Model diagram, not a screenshot. The vertical split regression selects
# the second page and resizes the copy; the source keeps its original ratio.
image = Image.new("RGB",(1344,496),"#f1f5f9")
draw = ImageDraw.Draw(image)
def text(x,y,label,size,color=ink,bold=False):
    draw.text((x,y),label,font=font(size,bold),anchor="lm",fill=color)
for x, name, split, ids, accent, tint in [
    (36,"Original group","Split A",("A1","A2"),blue,"#e1effe"),
    (710,"Copied group","Split B",("B1","B2"),green,"#e2f6eb")]:
    draw.rounded_rectangle((x,30,x+598,466),22,fill="white",outline="#ced8e3",width=2)
    text(x+30,76,name,33,ink,True)
    text(x+428,76,split,29,accent,True)
    for i, title in enumerate(["Tickets","Timetable"]):
        y=120+i*100
        draw.rounded_rectangle((x+28,y,x+570,y+86),12,fill=tint if i else "#f3f6f9")
        text(x+48,y+42,ids[i],26,accent,True)
        text(x+126,y+42,title,28,ink,True)
        if i: text(x+425,y+42,"Focused",25,accent,True)
    text(x+30,353,"Pane sizes after resizing the copy",24,secondary)
    length = 542
    cut = round(length*(0.35 if split=="Split A" else 0.60))
    draw.rounded_rectangle((x+28,390,x+28+length,434),9,fill=tint)
    draw.rounded_rectangle((x+28,390,x+28+cut,434),9,fill=accent)
    text(x+45,412, "35%" if split=="Split A" else "60%",24,"white",True)
    text(x+489,412,"65%" if split=="Split A" else "40%",24,accent,True)
for y in [163,263]:
    draw.line((638,y,701,y),fill=secondary,width=4)
    draw.polygon([(701,y),(685,y-10),(685,y+10)],fill=secondary)
image.save("split.png")
