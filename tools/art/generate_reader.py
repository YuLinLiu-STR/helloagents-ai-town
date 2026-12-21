"""用游戏角色的深紫发、蓝衣和金黄围巾绘制标题页专属像素精灵。"""
from __future__ import annotations

from pathlib import Path
from math import cos, pi, radians, sin

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "helloagents-ai-town" / "assets" / "ui"
INK, DARK, EDGE = "#0b0920", "#171531", "#322452"
CYAN, ICE, PINK, ROSE = "#22d5ff", "#adffff", "#ff449e", "#b92f81"
SKIN, PEACH, SHADE = "#ffdbb2", "#f4a387", "#bf6371"
BLUE, NAVY, LIGHT = "#33487c", "#1b264e", "#5576b5"
GOLD, LEMON, AMBER = "#ffbc39", "#fff499", "#d55d22"
HAIR, LILAC = "#36295b", "#63457f"


def reader() -> Image.Image:
    image = Image.new("RGBA", (120, 148))
    d = ImageDraw.Draw(image)

    def poly(color, *coords):
        d.polygon(coords, fill=color)

    def line(color, *coords):
        d.line(coords, fill=color)

    def box(color, *coords):
        d.rectangle(coords, fill=color)

    # 黑伞：内衬、伞骨和两侧霓虹反光
    poly(INK, 2,40, 8,27, 18,17, 33,9, 51,5, 69,5, 87,9, 102,17, 113,28, 118,40,
         98,46, 83,47, 61,49, 40,47, 22,47)
    poly("#102446", 4,38, 58,20, 29,46)
    poly("#381339", 64,20, 116,38, 92,46)
    line("#1565a1", 5,39, 24,44, 39,46)
    line(ROSE, 86,46, 101,44, 116,39)
    box(INK,58,0,62,6)
    box("#375280",59,1,61,5)
    box(CYAN,59,1,59,4)
    for side in (-1, 1):
        def mirror(coords):
            return [60 + side * x if i % 2 == 0 else x for i, x in enumerate(coords)]
        shine, mid = (CYAN,"#176895") if side < 0 else (PINK,"#962663")
        poly("#121329",*mirror([0,5, 14,7, 30,11, 43,19, 53,30, 57,39, 46,36, 36,39, 25,35, 12,38, 0,35]))
        poly("#17243e" if side < 0 else "#281934",*mirror([2,6, 27,10, 42,18, 52,29, 56,38, 46,35, 37,38, 33,24, 20,12]))
        poly("#0b0c1e",*mirror([0,6, 12,11, 17,20, 20,36, 12,38, 0,35]))
        poly(mid,*mirror([11,7, 28,10, 41,17, 52,28, 55,37, 47,26, 39,21, 40,24, 30,16]))
        line(shine,*mirror([1,5, 12,6, 29,10, 42,17, 52,27, 57,38]))
        line(mid,*mirror([2,6, 17,10, 27,17, 34,26, 37,38]))
        line(shine,*mirror([39,17, 46,23, 52,31]))
        line(shine,*mirror([26,16, 32,23]))
        line(mid,*mirror([0,35, 12,38, 25,35, 36,39, 46,36, 57,40]))
        for x, y in [(31,13),(49,26),(41,21),(23,26),(52,34),(14,18),(36,32)]:
            line(shine,*mirror([x,y,x+1,y+1]))
    line(ICE,18,20,24,16,30,13)
    line("#ff9cd7",86,10,94,14)
    # 腰背靠着横杆，双腿伸直，脚尖略向外。
    box(INK,40,98,74,109)
    box(NAVY,42,100,72,106)
    box(DARK,52,104,63,108)
    for side in (-1, 1):
        def leg(coords):
            return [57 + side * x if i % 2 == 0 else x for i, x in enumerate(coords)]
        rim = CYAN if side < 0 else PINK
        mid = "#356197" if side < 0 else "#773675"
        poly(INK,*leg([1,106, 17,103, 18,132, 17,136, 21,139, 22,144,
                       20,146, 4,146, 2,144, 2,139, 3,134, 2,124]))
        poly(NAVY,*leg([2,106, 16,104, 16,131, 5,132, 4,124]))
        poly("#2c3765",*leg([7,107, 15,106, 15,129, 11,130, 8,124]))
        poly(DARK,*leg([3,107, 9,107, 6,112, 6,116, 11,119,
                        6,119, 7,128, 4,130]))
        line(mid,*leg([14,107, 14,130]))
        line(rim,*leg([16,107, 17,123, 17,131]))
        line(BLUE,*leg([8,120, 13,119]))
        poly("#111428",*leg([3,131, 17,130, 17,136, 3,136]))
        line(LIGHT,*leg([5,132, 15,131]))
        line(mid,*leg([11,133, 16,133]))
        poly("#313965",*leg([5,135, 15,135, 20,140, 20,143, 4,143]))
        poly(LIGHT,*leg([9,139, 15,138, 19,140, 19,141, 9,141]))
        line(INK,*leg([4,142, 20,142]))
        line("#dbe4ff",*leg([5,143, 20,143]))
        line("#8f91bf",*leg([5,144, 19,144]))
        line(rim,*leg([16,136, 20,140, 20,142]))
        line("#dbe4ff",*leg([8,136, 13,136]))
        line("#dbe4ff",*leg([9,138, 14,138]))
    line(INK,56,107,58,107)

    # 宽松短夹克、衣摆、两侧衣袖
    poly(INK,42,68, 53,64, 74,67, 83,73, 91,89, 90,95, 84,99, 77,98, 76,105,
         65,108, 47,105, 37,106, 35,101, 36,96, 30,95, 27,89, 31,77)
    poly(BLUE, 39,74, 52,66, 72,69, 78,75, 73,103, 64,105, 39,102)
    poly(NAVY,55,71,69,77,65,92,72,99,60,98,63,105,44,103)
    poly(DARK,55,76,64,75,57,100,47,100)
    line(ICE,57,81,53,98)
    box(INK,40,100,60,103)
    box(LIGHT,44,100,54,101)
    line(CYAN,37,98,37,103,43,103)
    line(PINK,74,97,74,104,68,106)
    poly(LIGHT,31,84,34,76,44,70,42,82,38,90,31,92)
    poly(BLUE,30,85,34,81,38,88,39,94,33,94,30,91)
    line(CYAN,29,88,34,76,42,71)
    line(ICE,30,89,35,92)
    poly(NAVY,71,72,80,74,89,89,88,94,84,96,76,96,72,89)
    poly(LIGHT,75,74,80,76,85,85,82,88,73,84)
    line(PINK,75,70,81,74,89,89,88,94,85,96)
    line("#fa9ea2",79,75,83,81)
    box(INK,64,90,72,96)
    box("#2c3768",65,91,71,95)
    box(CYAN,66,92,69,92)
    # 伞柄穿过握拳处，另一只手的手指随书绘制。
    poly(INK,78,37,81,37,83,92,79,92)
    line("#556390",79,37,80,91)
    line("#c1d6ed",80,38,81,91)
    line(PINK,81,45,82,77)
    box(INK,73,79,84,88)
    box(SHADE,74,80,83,87)
    box(SKIN,75,80,81,85)
    box(PEACH,74,82,76,85)
    box(PEACH,79,83,81,83)
    line(INK,82,87,82,94,80,96,76,96,74,94,74,92)
    line(ICE,81,88,81,93,79,95,77,95,75,93)
    line(LIGHT,80,88,80,93,77,94)
    return image


FRAMES = 48


def ease(t: float, a: float, b: float) -> float:
    k = min(1., max(0., (t-a)/(b-a)))
    return k*k*(3-2*k)


def gesture(t: float, close: bool) -> Image.Image:
    """先看向书，再转腕、收拢书页，最后跟随前臂下落。"""
    image = Image.new("RGBA", (120, 148))
    d = ImageDraw.Draw(image)
    dip = ease(t, 0, .17) - ease(t, .17, .42)
    gather = ease(t, .14, .41) - ease(t, .46, .85)
    shut = ease(t, .32, .64) if close else 0.
    rest = ease(t, .57, .9) if close else 0.
    settle = ease(t, .79, .90) - ease(t, .9, 1.) if close else 0.
    look_up = ease(t, .60, .88) if close else 0.
    nod = ease(t, .0, .23) - ease(t, .27, .62)
    blink = close and .58 < t < .68
    dx = round(-1.5*nod + 1.8*look_up)
    dy = round(2*nod - 2.6*look_up + 0.9*settle)

    def offset(coords):
        return [v + (dx if i % 2 == 0 else dy) for i,v in enumerate(coords)]

    def poly(color, *coords):
        d.polygon(offset(coords), fill=color)

    def line(color, *coords):
        d.line(offset(coords), fill=color)

    def box(color, *coords):
        d.rectangle(offset(coords), fill=color)

    # 头部和刘海
    poly(INK,33,56,32,46,35,38,41,33,49,30,56,31,60,27,60,31,70,32,68,34,75,37,79,44,
         79,54,76,63,71,68,62,71,47,70,37,64)
    poly(HAIR,34,48,38,38,48,33,65,33,74,38,77,45,76,57,71,65,39,62)
    poly(SHADE,39,54,71,52,72,63,65,69,49,70,41,65)
    poly(PEACH,40,53,69,53,69,64,63,68,48,68,41,64)
    poly(SKIN,42,53,65,54,68,58,67,64,62,67,48,67,42,63)
    box(SHADE,70,56,74,62)
    box(PEACH,71,56,73,60)
    for x in (45,59):
        if blink:
            box(INK,x-1,60,x+3,60)
        else:
            top = 57 - round(2*look_up) + round(nod)
            box(INK,x-1,top,x+3,top)
            box(INK,x,top+1,x+3,61-round(look_up))
            box("#5d4669",x+1,60-round(look_up),x+2,61-round(look_up))
            box("#fefaff",x+1,top+1,x+1,top+1)
        box("#ee8c84",x-2,62,x+1,62)
    box("#ac595e",52,64,54,64)
    if look_up > .75:
        box("#ac595e",55,63,55,63)
    poly(DARK,35,48,45,39,69,42,76,51,73,54,70,59,67,55,65,50,64,53,58,54,54,50,
         50,54,44,55,46,50,41,54,40,61,36,57)
    poly(HAIR,35,45,41,37,52,33,64,34,71,37,76,45,73,51,68,46,66,48,60,47,
         62,51,55,47,50,51,51,45,45,50,41,49,37,54,38,47)
    poly(LILAC,38,43,42,37,52,34,64,35,70,39,60,37,54,39,57,40,48,39,44,43,44,40)
    line("#3796da",35,49,36,43,40,37,47,34)
    line(CYAN,34,52,34,45,37,39,43,35)
    box(ICE,38,38,40,39)
    box("#9473ac",47,36,52,37)
    box("#9671a5",55,36,57,36)
    line(PINK,67,34,74,38,78,45,77,54)
    line(ROSE,70,40,74,44,75,49)
    line(CYAN,36,56,38,62,43,66)
    dx, dy = 0, 0
    # 金色围巾
    poly(INK,41,65,51,69,62,68,73,64,76,70,69,77,70,86,65,91,58,89,59,78,46,76,40,71)
    poly(AMBER,43,67,53,70,64,69,72,66,74,70,67,75,68,85,64,89,60,87,62,76,47,75,42,71)
    poly(GOLD,43,68,51,70,64,70,73,66,72,70,66,73,54,74,43,71)
    poly(GOLD,66,74,65,85,61,86,62,79)
    line(LEMON,44,68,51,71,60,71)
    line(LEMON,64,70,71,67)
    # 头部回正后视线离开书，握书手臂略晚于手腕落下。
    dx, dy = 0, 0
    if close:
        x = 49 - 3*dip + 5*gather + 6*shut - 5*rest
        y = 95 + 3*dip - 2.3*gather + 6*rest + 1.5*settle
        tilt = radians(-7*dip + 10*gather - 18*rest + 4*settle)
    else:
        x = 49 - 1.5*dip + 2*gather
        y = 95 + dip + gather + sin(2*pi*t)
        tilt = radians(-3*dip + 5*gather - 3*sin(2*pi*t))
    # 书脊为竖轴。把外壳和纸叠分别绕轴旋转，投影出内页的上沿。
    def local(u: float, v: float) -> tuple[int, int]:
        return round(x + u*cos(tilt) - v*sin(tilt)), round(y + u*sin(tilt) + v*cos(tilt))

    def point(angle: float, u: float, v: float, thick: float = 0.) -> tuple[int,int]:
        along = u*cos(angle) - thick*sin(angle)
        depth = u*sin(angle) + thick*cos(angle)
        return local(along, v - depth * (.43 - .16*rest - .10*sin(pi*shut)))

    front = radians(157 + 10*shut - 5*gather)
    back = radians(23 + 144*shut)
    # 手肘弯曲，掌根托住书脊。抬起时露出袖口，放下时收回。
    grip = round(7 - 3*ease(t, .12, .32) + 4*shut) if close else 7
    wx, wy = local(-grip, 0)
    elbow = (31+round(2*gather), 89+round(3*rest - 2*gather))
    for width, color in ((13,INK),(10,BLUE),(6,NAVY)):
        d.line([elbow,(wx-1,wy)], color,width)
    d.line([(elbow[0]-3,elbow[1]+3),(wx-5,wy+4)],CYAN)
    d.rectangle((wx-7,wy-4,wx-2,wy+4),INK)
    d.line((wx-6,wy-3,wx-6,wy+3),LIGHT)
    d.polygon([local(-grip-4,1),local(-grip,-4),local(1,-4),local(1,0),
               local(-grip+2,3),local(-grip,4)], SHADE,INK)

    def panel(a, u1, u2, v1, v2, fill, stroke=None, thickness=0.):
        pts = [point(a,u,v,thickness) for u,v in ((u1,v1),(u2,v1),(u2,v2),(u1,v2))]
        d.polygon(pts,fill,stroke)

    def pages(a, side):
        # 纸叠有厚度，合拢时内页的白边仍可见。
        pts = [point(a,u,-17,h) for u,h in ((0,0),(16,0),(16,side*3),(0,side*3))]
        d.polygon(pts, "#ffebbc",INK)
        d.line([point(a,1,-17,side), point(a,15,-17,side)], "#fff7cb")
        d.line([point(a,16,-17,side*2),point(a,16,-2,side*2)], "#e1ab7e",2)

    if not close and .16 < t < .86:
        # 单页有一点卷曲，纸角最后才落下。
        turn = ease(t,.16,.86)
        sweep = front + (back-front)*turn
        bend = sin(pi*turn)
        corner = point(sweep,16,-17-4*bend)
        mid = point(sweep+.32*bend,9,-17-4*bend)
        d.polygon([point(sweep,0,-16),mid,corner,point(sweep,16,-14),point(sweep,0,-14)],
                  "#fff1bf",INK)
        d.line([mid,corner],"#fff9dd")
    # 离镜头更远的封底先绘制，其自由边划过弧线，最终落在封面背后。
    panel(back,0,17,-17,0,"#103451",INK,2.5*shut)
    if cos(back) > 0:
        panel(back,1,16,-16,-2,"#14708a")
        for v,col in ((-16,CYAN),(-3,"#4694a2")):
            d.line([point(back,1,v),point(back,16,v)],col)
        d.line([point(back,5,-8),point(back,12,-8)],"#58babb")
    else:
        panel(back,1,16,-16,-1,"#f0cf99",INK,2)
    pages(back,1)
    panel(front,0,17,-17,0,"#154669",INK)
    panel(front,2,16,-16,-2,"#17788b")
    d.line([point(front,2,-16),point(front,16,-16)],"#6af7eb")
    d.line([point(front,2,-3),point(front,16,-3)],"#74acb1")
    d.line([local(0,-17),local(0,0)],INK,2)
    d.line([local(-2,-16),local(-2,-1)],"#032342")
    pages(front,-1)
    cx,cy = point(front,9,-10)
    for row,radius in enumerate([0,0,1,2,4,2,1,0,0]):
        d.line((cx-radius,cy+row-4,cx+radius,cy+row-4),GOLD)
    d.line((cx,cy-2,cx,cy+1),LEMON)
    d.point((cx+4,cy-3),"#fff4c4")
    d.point((cx-4,cy+3),"#fff4c4")
    swing = 2*sin(4*pi*t)*sin(pi*t)
    d.line([local(-3,-2),local(-3+swing,4)],"#f54a76",2)
    # 拇指在合上时移向上沿，随后贴紧封面。
    press = round(gather*2+shut)
    d.polygon([local(-grip+u,v) for u,v in [(-5,0),(-3,-4),(0,-5-press),(3,-5-press),
               (4,-2),(4,2),(1,4),(-4,4),(-5,2)]],SHADE,INK)
    d.rectangle((wx-3,wy-2,wx+2,wy+2),PEACH)
    d.rectangle((wx-2,wy-3-press,wx+2,wy),SKIN)
    d.line((wx-3,wy,wx-1,wy),SKIN)
    d.line((wx-2,wy-1,wx,wy-1),PEACH)
    return image


def generate(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    reader().save(out / "title_reader.png")
    sheet = Image.new("RGBA", (120*8, 148*12))
    for row, close in enumerate((False, True)):
        for i in range(FRAMES):
            sprite = gesture(i / (FRAMES-1), close)
            sheet.paste(sprite,(120*(i%8),148*(i//8+row*6)))
    sheet.save(out / "title_reading.png")


if __name__ == "__main__":
    generate(OUT)


