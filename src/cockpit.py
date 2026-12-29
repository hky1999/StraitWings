"""Captain view. Separate cockpit geometry and live instruments in front of the eye."""
from math import pi, cos, sin, radians
from PIL import Image, ImageDraw
from .mesh import Mesh, texture, font, WHITE
from .flight import FT,KT

CHARCOAL=(31,38,46)
PANEL=(65,72,79)
EDGE=(107,118,124)
INK=(8,12,16)
GREEN=(104,251,163)
GOLD=(255,194,71)
PINK=(237,112,239)
CYAN=(90,226,255)


def readouts(f):
    im=Image.new('RGB',(1428,420),INK)
    d=ImageDraw.Draw(im)
    def txt(x,y,label,n=20,c=WHITE):
        d.text((x,y),str(label),c,font=font(n,'consolab.ttf'),anchor='mm')
    # Attitude indicator
    p=-radians(f.bank)
    def rotate(x,y):
        y+=5*f.pitch
        return 223+x*cos(p)-y*sin(p),209+x*sin(p)+y*cos(p)
    d.rectangle((0,0,452,420),(29,118,176))
    d.polygon([rotate(i,j) for i,j in ((-450,0),(450,0),(450,460),(-450,460))],(133,80,41))
    d.line([rotate(-300,0),rotate(300,0)],WHITE,3)
    for h in range(-50,55,5):
        if h==0:
            continue
        w=45 if h%10==0 else 20
        d.line([rotate(-w,h*5),rotate(w,h*5)],WHITE,2)
        if w==45:
            txt(*rotate(w+16,h*5),abs(h),15)
    for x in (0,364):
        d.rectangle((x,0,x+87,420),(39,48,56))
    for k in range(-5,6):
        y=210+k*36
        txt(39,y,int(f.v*KT)-k*10,17)
        txt(413,y,round(f.z*FT/100)*100-k*100,17)
    for x,label in [(44,f"{f.v*KT:03.0f}"),(407,f"{f.z*FT:04.0f}")]:
        d.rectangle((x-42,184,x+42,236),INK,WHITE,2)
        txt(x,210,label,27)
    d.rectangle((0,0,452,38),INK)
    d.rectangle((0,371,452,420),INK)
    txt(220,21,'SPD     |     HDG     |     ALT',20,GREEN)
    txt(223,395,f"{f.heading:03.0f} MAG",24)
    for s in (-1,1):
        d.line([(223+90*s,210),(223+43*s,210),(223+43*s,223)],INK,10)
        d.line([(223+90*s,210),(223+43*s,210),(223+43*s,223)],GOLD,4)
    d.rectangle((219,205,228,214),GOLD)
    d.rectangle((452,0,1428,420),INK)
    # Course / map and engine displays
    for x in (462,946):
        d.rectangle((x,0,x+17,420),PANEL)
    for r in (72,144,216,275):
        d.arc((711-r,334-r,711+r,334+r),224,316,(133,160,166),2)
    for a in range(-45,46,5):
        k=radians(a)
        d.line([(711+cos(k-pi/2)*r,334+sin(k-pi/2)*r) for r in (265,275)],WHITE,3)
        if a%15==0:
            txt(711+303*sin(k),334-303*cos(k),f"{(f.heading+a)%360:03.0f}",18)
    txt(545,21,f"GS {f.v*KT:.0f}",19,GREEN)
    txt(873,21,"RW 05",19,CYAN)
    drift = max(-101,min(101,-f.x*.3))
    d.line((711+drift,64,711+drift,380),PINK,3)
    d.polygon([(711,317),(695,345),(711,340),(727,345)],WHITE)
    txt(711,396,f"VS {f.w*197:+.0f} FPM",21,GREEN)
    for x in (1080,1310):
        for y,pct in ((105,21+f.power*78),(277,31+f.power*57)):
            d.ellipse((x-70,y-70,x+70,y+70),fill=(26,32,39))
            d.arc((x-70,y-70,x+70,y+70),135,405,WHITE,3)
            d.arc((x-68,y-68,x+68,y+68),135,135+2.7*pct,GREEN,6)
            a=radians(135+2.7*pct)
            d.line((x,y,x+64*cos(a),y+64*sin(a)),WHITE,4)
            txt(x,y+25,f"{pct:.1f}",24)
    txt(1194,88,"N1",22,CYAN)
    txt(1194,257,"N2",22,CYAN)
    txt(1195,390,f"FLAPS {f.flaps:.0f}    TRIM {f.trim:+.1f}",23,GREEN)
    return im


class Cockpit:
    def __init__(self,world):
        self.root=world.attachNewNode("flight deck")
        m=Mesh()
        # Local coordinate system relative to the pilot's eye.
        m.box((.24,1.1,-.52),(3.34,.36,.72),PANEL)
        m.box((.24,.94,-.16),(3.48,.42,.07),CHARCOAL)
        m.box((.24,.875,-.213),(3.38,.095,.124),EDGE)
        m.box((.14,.66,.56),(3.42,1.02,.20),PANEL)
        for x,s in [(-.61,-1),(.535,1),(1.445,1)]:
            m.tube((x,1.07,-.18),(x*.82,.8,.53),.042,CHARCOAL)
            m.tube((x+.017*s,1.07,-.16),(x*.82+.017*s,.8,.53),.043,EDGE)
            m.tube((x,1.08,-.14),(x*.44,1.07,-.095),.008,INK)
        for i in range(23):
            x=(i-9)*.086
            m.tube((x,.857,-.224),(x,.797,-.224),.024,CHARCOAL)
            m.tube((x,.798,-.224),(x,.789,-.224),.018,EDGE)
            m.box((x,.784,-.213),(.003,.003,.009),WHITE)
        m.box((.171,.825,-.45),(1.18,.05,.374),CHARCOAL)
        for x in (-.497,.854):
            for i in range(6):
                m.tube((x,.87,-.32-i*.052),(x,.79,-.32-i*.052),.018,EDGE)
        m.finish(self.root,"glareshield and brow").setZ(-.054)
        strip=Image.new("RGB",(1840,120),PANEL)
        d=ImageDraw.Draw(strip)
        for i,(name,number) in enumerate((("COURSE","050"),("A/T","ARM"),("IAS / MACH","140"),
                ("HEADING","050"),("ALTITUDE","0500"),("VERT SPEED","----"),("AP ENGAGE","OFF"))):
            x=134+i*262
            d.text((x,22),name,WHITE,font=font(28,"consolab.ttf"),anchor="mm")
            d.rounded_rectangle((x-90,46,x+90,111),6,INK,EDGE,2)
            d.text((x,80),number,(255,213,144),font=font(55,"consolab.ttf"),anchor="mm")
        stripmesh=Mesh()
        stripmesh.face([(-.558,.711,-.237),(.584,.711,-.237),(.584,.711,-.162),(-.558,.711,-.162)],WHITE)
        stripmesh.finish(self.root,"mode panel",texture(strip),6)
        cm=Mesh()
        cm.face([(-.402,.798,-.62),(.745,.798,-.62),(.745,.798,-.284),(-.402,.798,-.284)],WHITE)
        self.display = cm.finish(self.root,"PFD ND EICAS",kind=6)
        self.display.setScale(.87,1,.78)
        self.display.setZ(-.097)
        self.last=-1
        self.wheel=self.root.attachNewNode("yoke")
        m=Mesh()
        for s in (-1,1):
            m.tube((0,0,0),(.113*s,0,-.014),.014,INK)
            m.tube((.113*s,0,-.014),(.142*s,0,.061),.018,INK)
            m.box((.141*s,0,.063),(.039,.04,.033),CHARCOAL)
            m.box((.14*s,-.02,.067),(.019,.005,.008),(191,67,45))
        m.box((0,0,0),(.085,.055,.075),INK)
        m.box((0,-.029,0),(.063,.009,.053),EDGE)
        m.finish(self.wheel,"control wheel")

    def update(self,f,t):
        self.root.setPos(*self.position(f))
        self.root.setHpr(-f.yaw,f.pitch,f.bank)
        self.wheel.setPos(-.085,.57-.063*f.elevator,-.46)
        self.wheel.setR(f.aileron*72)
        if t-self.last > 1/16:
            self.display.setTexture(texture(readouts(f),False))
            self.last=t

    @staticmethod
    def position(f):
        h=radians(f.yaw)
        return f.x+16*sin(h),f.y+16*cos(h),f.z+3.71+16*sin(radians(f.pitch))
