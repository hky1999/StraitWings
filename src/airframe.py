"""B-5487 exterior. Metres, +Y nose, +Z up. Origin on ground beneath the cabin."""
from math import sin,cos,tau,pi,sqrt
from panda3d.core import Vec3,Quat
from PIL import Image, ImageDraw

from .mesh import Mesh, texture, font, WHITE
from .paint import HALF, SPAN, HEIGHT, SPEC, BLUE, BODY, INK, body_texture, tail_texture

METAL = (157,172,184)
ALLOY = (204,212,219)
TIRE = (24,26,34)
DARK = (47,57,68)
GLASS = (20,43,63)
# Station, half breadth, crown, keel. Extra stations around the windshield and radome.
STATIONS = [
    (-18.285,.12,4.62,3.81),(-17.1,.53,4.95,3.11),(-15.5,.97,4.94,2.54),
    (-13.2,1.43,4.93,1.87),(-11.1,1.74,4.93,1.46),(-8.9,1.865,4.93,1.19),
    (-6,1.88,4.93,1.045),(0,1.88,4.93,1.01)]
# Distance aft of radome tip, half breadth, crown and keel, calibrated from
# D6-58325-7 §2.2.6. Nose section curvature is interpolated between measurements.
PROFILE = [(0,.003,2.405,2.40),(.027,.164,2.559,2.248),(.094,.30,2.703,2.111),
           (.215,.407,2.82,1.99),(.36,.491,2.91,1.90),(.58,.564,3.04,1.78),
           (.9,.67,3.20,1.62),(1.22,.77,3.38,1.49),(1.55,.88,3.67,1.37),
           (1.83,.963,3.86,1.29),(2.12,1.058,4.045,1.22),(2.5,1.16,4.24,1.145),
           (2.85,1.255,4.375,1.09),(3.25,1.356,4.48,1.045),(3.75,1.462,4.56,1.025),
           (4.25,1.564,4.64,1.015),(5.2,1.71,4.755,1.01),(6.4,1.808,4.866,1.01),
           (7.5,1.856,4.916,1.01),(9.,1.88,4.93,1.01)]
STATIONS.extend((HALF-d,r,u,l) for d,r,u,l in reversed(PROFILE))


def shell(y, angle, side, extra=0):
    for a,b in zip(STATIONS,STATIONS[1:]):
        if a[0] <= y <= b[0]:
            t = (y-a[0])/(b[0]-a[0])
            r,u,l = (p+(q-p)*t for p,q in zip(a[1:],b[1:]))
            return (side*(r+extra)*sin(angle),y,(u+l)/2 + ((u-l)/2+extra)*cos(angle))
    raise ValueError(y)


def cabin(root, m):
    for side in [-1,1]:
        body = Mesh()
        rows,uv = [],[]
        for y,*_ in STATIONS:
            rows.append([shell(y,pi*i/56,side) for i in range(57)])
            uv.append([(.5 + side*y/(2*HALF),1-i/56) for i in range(57)])
        body.grid(rows,WHITE,uv)
        body.finish(root,"pressure hull",body_texture(side))
        # The glass is flat. A lofted surround joins its edges back to the hull.
        # Per corner: breadth, distance aft of tip, height.
        bottom = [(0,1.18,3.413),(.75,1.67,3.37),(.996,2.16,3.245),(1.182,2.96,3.46)]
        top = [(0,1.78,3.91),(.82,2.00,3.88),(1.003,2.33,3.87),(1.115,2.86,3.81)]
        def corner(p):
            x,d,z=p
            return Vec3(side*x, HALF-d,z)
        for rail, offsets in [(top,[(2.17,0),(2.58,.58),(3.0,.738),(3.3,.934)]),
                              (bottom,[(1.08,0),(1.62,1.03),(2.06,1.34),(2.92,1.31)])]:
            lip = [corner(pt) for pt in rail]
            shoulder = [shell(HALF-d,a,side) for d,a in offsets]
            m.grid([lip,shoulder],BODY)
        for idx in range(3):
            pts = [corner(row[j]) for row,j in [
                (bottom,idx),(bottom,idx+1),(top,idx+1),(top,idx)]]
            mid = sum(pts,Vec3(0))/4
            for a,b in zip(pts,pts[1:]+pts[:1]):
                def inside(v):
                    return Vec3(v.x*.73,v.y-.28,v.z-.30)
                m.face([a,b,inside(b),inside(a)],BODY)
            m.face(pts,BODY)
            pane = [(p-mid)*.85+mid+Vec3(.015*side,.018,.022) for p in pts]
            glass = Mesh()
            glass.face(pane,GLASS)
            glass.finish(root,"windscreen",kind=7)
            for a,b in zip(pane,pane[1:]+pane[:1]):
                m.tube(a,b,.012,DARK,8)
            if idx==0:
                a,b = pane[:2]
                arm = a+(b-a)*.80+Vec3(.018*side,.036,.09)
                m.tube(a+(b-a)*.14,arm,.011,TIRE,7)
                m.tube(arm-(b-a)*.36,arm+(b-a)*.08,.014,TIRE,7)
        for i in range(36):
            m.tube(shell(HALF-.9,pi*i/36,side,.002),
                   shell(HALF-.9,pi*(i+1)/36,side,.002),.007,METAL,5)
    m.tube((0,-17.92,4.27),(0,-18.325,4.29),.375,METAL,24,.23)
    m.tube((0,-18.33,4.29),(0,-18.36,4.29),.17,TIRE,24)
    for y in (-8.9,-2.1,5.5,10.8):
        m.face([(0,y,4.92),(0,y-.21,4.92),(0,y-.35,5.23),(0,y-.21,5.23)],BODY)
    for z in (1.,4.96):
        m.tube((0,2,z-.045),(0,2,z+.045),.108,(237,43,32),12)


def engine(root, m, x):
    # Flattened lower lip, inner acoustic liner, fan disk, exhaust core, pylon.
    z = 1.385
    def ring(y,r,floor=.90):
        return [(x+r*cos(i*tau/48), y,z+r*.846*max(-floor,sin(i*tau/48))) for i in range(49)]
    profile = [(1.35,.75),(2.15,1.06),(3.24,1.21),(4.62,1.22),(5.19,1.16),
               (5.32,1.11),(5.37,1.035),(5.33,.974),(5.15,.93),(4.42,.90)]
    for a,b,col in [(0,4,BODY),(4,8,METAL),(8,9,DARK)]:
        m.grid([ring(y,r) for y,r in profile[a:b+1]],col,loop=True)
    m.tube((x,4.3,z),(x,4.42,z),.80,(15,21,28),44)
    m.tube((x,.12,z),(x,1.44,z),.53,METAL,32,.79)
    m.tube((x,-.24,z),(x,.16,z),.12,DARK,32,.53)
    m.tube((x,1.24,z),(x,1.47,z),.75,DARK,32,.81)
    for y in (2.22,4.57):
        m.grid([ring(y,1.10 if y<3 else 1.226),ring(y+.021,1.107 if y<3 else 1.226)],METAL,loop=True)
    # Solid pylon, with a faired spine following the top of the nacelle.
    pylon = [(y,h,w) for y,h,w in [(-1,2.13,.16),(1.8,1.94,.27),(4.92,2.29,.10),
                                   (4.32,2.53,.14),(2.35,2.72,.23),(-1,2.54,.16)]]
    for i in range(len(pylon)):
        m.face([(x+s*pylon[j][2],pylon[j][0],pylon[j][1])
                for s,j in [(-1,i-1),(1,i-1),(1,i),(-1,i)]],ALLOY)
    for s in (-1,1):
        face=[(x+s*w,y,h) for y,h,w in pylon]
        for i in range(1,len(face)-1):
            m.face([face[0],face[i],face[i+1]],BODY)
    fan = Mesh()
    for i in range(24):
        a = tau*i/24
        fan.face([(r*cos(a+da),dy,r*sin(a+da)) for r,da,dy in
                  [(.16,0,0),(.795,.24,0),(.795,.42,.025),(.16,.19,.05)]],(78,89,99))
    fan.tube((0,.01,0),(0,.38,0),.22,TIRE,28,.045)
    fan.box((.065,.3,0),(.08,.04,.034),WHITE)
    node = fan.finish(root,"CFM56 fan")
    node.setPos(x,4.46,z)
    return node


def gear(root,x,y,main):
    m = Mesh()
    z = 1.69 if main else 1.53
    r = .56 if main else .365
    width = .37 if main else .21
    for s in (-1,1):
        xc = s*width*.74
        profile = [(-.51,.48),(-.5,.85),(-.37,.97),(0,1),(.37,.97),(.5,.85),(.51,.48)]
        m.grid([[(xc+d*width,r*rr*cos(tau*j/28),r*rr*sin(tau*j/28)+r-z) for j in range(29)]
                for d,rr in profile],TIRE,loop=True)
        m.tube((xc-width*.52,0,r-z),(xc+width*.52,0,r-z),r*.52,ALLOY,24)
        m.tube((xc-width*.54,0,r-z),(xc+width*.54,0,r-z),r*.21,DARK,20)
        for j in range(8):
            cy,cz = .37*r*cos(j*pi/4), .37*r*sin(j*pi/4)+r-z
            m.tube((xc,cy,cz),(xc+s*.54*width,cy,cz),r*.06,DARK,6)
    m.tube((0,0,r-z),(0,0,0),.092,METAL)
    m.tube((0,0,r-z+.44),(0,0,0),.14,ALLOY)
    m.tube((0,0,r-z+.4),(0,-.7,0),.052,DARK)
    m.tube((0,0,r-z+.55),(-x*.23,.14,0),.063,METAL)
    m.tube((0,0,r-z+.25),(0,.22,r-z+.55),.035,DARK)
    node = m.finish(root,"main gear" if main else "nose gear")
    node.setPos(x,y,z)
    if not main:
        im = Image.new('RGB',(256,64),BLUE)
        ImageDraw.Draw(im).text((128,32),SPEC["registration"][2:],WHITE,font=font(44),anchor="mm")
        door = Mesh()
        for s in (-1,1):
            door.face([(s*.32,s*a,b) for a,b in [(-.75,-.75),(.76,-.75),(.76,-.43),(-.75,-.43)]],WHITE)
        door.finish(node,"nose doors",texture(im))
    return node


class Hinge:
    def __init__(self, parent, name, a, b):
        self.pt = Vec3(*a)
        self.axis = (Vec3(*b)-self.pt).normalized()
        self.node = parent.attachNewNode(name)
        self.content = self.node.attachNewNode("parts")
        self.content.setPos(-self.pt)
        self.set(0)

    def set(self, angle, shift=(0,0,0)):
        q = Quat()
        q.setFromAxisAngle(angle,self.axis)
        self.node.setQuat(q)
        self.node.setPos(self.pt+Vec3(*shift))


def fin(root):
    pivot = Hinge(root,"rudder",(0,-15.24,5),(0,-17.76,HEIGHT))
    for s in (-1,1):
        tex = tail_texture(s)
        for rudder in (False,True):
            mesh,rows,uv = Mesh(),[],[]
            for z,le,te,r in [(4.61,-8.3,-16.9,.34),(4.94,-9.1,-17.05,.33),(6.6,-11.65,-17.31,.30),
                               (7.0,-12.42,-17.43,.29),(7.5,-12.97,-17.56,.27),
                               (12.38,-16.93,-18.86,.112),(HEIGHT,-17.15,-18.9,.080)]:
                hinge = -15.24-2.52*(z-5)/(HEIGHT-5)
                line = [(hinge-.016,.72),(te,.07)] if rudder else [(le,0),(le+(hinge-le)*.06,.65),
                        (le+(hinge-le)*.27,1),(hinge,.73)]
                rows.append([(s*r*w,y,z) for y,w in line])
                uv.append([(.5+s*(y+15.45)/9.2,(z-5)/(HEIGHT-5)) for y,w in line])
            mesh.grid(rows,WHITE,uv)
            mesh.finish(pivot.content if rudder else root,"vertical fin",tex)
            if not rudder:
                trim = Mesh()
                for a,b in zip(rows[2:],rows[3:]):
                    trim.tube(a[0],b[0],.044,BODY,6)
                trim.finish(root,"fin leading edge")
    return pivot


def plan(x,tail):
    if tail:
        return -13.18-.69*x, -16.92-.392*x, 4.26+.146*x, .23-.021*x
    return 6.15-.659*min(x,5.7)-.514*max(0,x-5.7), -1.69-.292*max(0,x-5.7), 1.89+.091*x, .44-.020*x


def foil(x,t,side,tail=False,face=1):
    front,back,z,r = plan(x,tail)
    h = r*(3.25*sqrt(t)*(1-t)*.79+.035)
    return (side*x,front+(back-front)*t,z+face*h+.14*(1-t))


def panel(parent,side,tail,start,end,a,b,name,color,moving=False):
    def at(x,t,f=1):
        return foil(x,t,side,tail,f)
    h = None
    if moving:
        pivot=b if name=="leading edge" else a
        h = Hinge(parent,name,at(start,pivot,0),at(end,pivot,0))
        parent = h.content
    m = Mesh()
    for f in (-1,1):
        m.grid([[at(x,a+(b-a)*(i/14)**1.5,f) for i in range(15)] for x in (start,end)],color)
    for x in (start,end):
        for i in range(10):
            lo,hi = a+(b-a)*i/10,a+(b-a)*(i+1)/10
            m.face([at(x,lo),at(x,hi),at(x,hi,-1),at(x,lo,-1)],METAL)
    for t in (a,b):
        m.face([at(start,t),at(end,t),at(end,t,-1),at(start,t,-1)],METAL)
    m.finish(parent,name)
    return h


class Wing:
    def __init__(self,root,s,m):
        self.side = s
        self.trim = Hinge(root,"stabilizer",(0,-14.4,4.6),(1,-14.4,4.6))
        panel(self.trim.content,s,True,.35,7.175,0,.70,"horizontal stabilizer",ALLOY)
        self.elevator = panel(self.trim.content,s,True,.35,7.175,.707,1,"elevator",BODY,True)
        self.slats,self.flaps,self.spoilers = [],[],[]
        cuts = [1.43,3.45,5.7,8.35,11.05,13.65,16.8]
        for a,b in zip(cuts,cuts[1:]):
            self.slats.append(panel(root,s,False,a,b-.012,0,.13,"leading edge",ALLOY,True))
        for a,b in [(1.33,5.7),(5.7,12.95),(12.95,16.8)]:
            panel(root,s,False,a,b,.13,.727,"wing box", (193,202,213))
            if b<=12.95:
                f = panel(root,s,False,a,b-.015,.732,.89,"main flap",ALLOY,True)
                aft = panel(f.content,s,False,a,b-.015,.895,1,"aft flap",BODY,True)
                self.flaps.append((f,aft))
            else:
                self.aileron = panel(root,s,False,a,b,.735,1,"aileron",BODY,True)
            for t in (.13,.39,.71):
                m.tube(foil(a,t,s),foil(b,t,s),.009,METAL,5)
        for i in range(4):
            a,b = 5.75+1.78*i,5.75+1.78*i+1.74
            def p(x,t):
                return Vec3(*foil(x,t,s))+Vec3(0,0,.015)
            h = Hinge(root,"flight spoiler",p(a,.516),p(b,.516))
            M = Mesh()
            M.face([p(a,.516),p(b,.516),p(b,.719),p(a,.719)],(185,195,207))
            M.finish(h.content,"spoiler")
            self.spoilers.append(h)
        for a in (3.7,6.8,9.53,12.6):
            _,y,z,r = plan(a,False)
            fairing=Mesh()
            arm=self.flaps[0 if a<5 else 1][0]
            p=foil(a,.76,s,False,-1)
            z0=p[2]-.129
            fairing.tube((a*s,p[1],z0),(a*s,y+.14,z0),.149,ALLOY,18,.141)
            fairing.tube((a*s,y+.14,z0),(a*s,y-.95,z0+.026),.141,ALLOY,18,.031)
            fairing.finish(arm.content,"flap track fairing")
            m.tube((a*s,p[1]+.8,z0),(a*s,p[1],z0),.032,ALLOY,14,.155)
        # Continuous rising, swept winglet. White inside and out on the reference.
        rows = []
        for x,y,z,c in [(16.8,-3.31,3.45,1.62),(17.14,-3.49,3.52,1.45),
                        (17.37,-3.72,3.71,1.31),(17.50,-3.98,3.95,1.24),
                        (SPAN-.08,-5.74,6.14,.52),(SPAN-.042,-5.85,6.24,.415)]:
            rows.append([(s*(x+dx),y-c*t,z+dz) for dx,t,dz in
                         [(0,0,0),(.042,.13,-.04),(.019,1,-.01),(-.019,1,.01),(-.042,.13,.04),(0,0,0)]])
        m.grid(rows,BODY,loop=True)
        for a,b in zip(rows,rows[1:]):
            m.tube(a[0],b[0],.022,METAL,6)
        m.tube(rows[0][0],rows[1][0],.072,(247,41,29) if s<0 else (5,241,180),8)

    def animate(self,f):
        s = self.side
        self.trim.set(-f.trim)
        self.elevator.set(-s*f.elevator*(23 if f.elevator>0 else 18))
        ail,sp = f.surfaces(s)
        self.aileron.set(-s*ail)
        for h in self.spoilers:
            h.set(-s*sp)
        for i,h in enumerate(self.slats):
            k = min(f.flaps,1) if i<2 else .58*min(f.flaps,1)+.42*min(1,max(0,(f.flaps-5)/3))
            h.set(-s*k*22,(0,.19*k,-.09*k))
        ratio = (f.flaps/40)**.66
        for h,aft in self.flaps:
            h.set(s*f.flaps*.78,(0,-.47*ratio,-.15*ratio))
            aft.set(s*f.flaps*.3,(0,-.16*ratio,-.045*ratio))


class Airframe:
    def __init__(self,parent):
        self.root = parent.attachNewNode(SPEC['registration'])
        m = Mesh()
        cabin(self.root,m)
        self.fin = fin(self.root)
        self.wings = [Wing(self.root,s,m) for s in (-1,1)]
        self.fans = []
        for side in (-1,1):
            mount = self.root.attachNewNode("CFM56-7B")
            nacelle = Mesh()
            self.fans.append(engine(mount,nacelle,4.76*side))
            nacelle.finish(mount,"nacelle")
            mount.setY(1.12)
        self.gear = [gear(self.root,s*2.86,HALF-4.09-15.60,True) for s in (-1,1)]
        self.nose = gear(self.root,0,HALF-4.09,False)
        m.finish(self.root,"fixed details")
        self.rotation = 0

    def update(self,f,dt):
        self.root.setPos(f.x,f.y,f.z+.016)
        self.root.setHpr(-f.yaw,f.pitch,f.bank)
        self.fin.set(f.rudder*27)
        for w in self.wings:
            w.animate(f)
        self.rotation = (self.rotation+dt*(110+2270*f.power))%360
        for fan in self.fans:
            fan.setR(self.rotation)
        for s,g in zip((-1,1),self.gear):
            g.setR(s*(1-f.gear)*92)
        self.nose.setP(-90*(1-f.gear))
        self.nose.setH(-f.rudder*26 if not f.airborne else 0)
