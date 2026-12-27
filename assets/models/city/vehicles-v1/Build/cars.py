def plate(x,z,s,key='plate',wid=.515):
    box((x,0,z),(.035,wid+.023,.136),K,.009)
    decal([(x+s*.019,s*y,z+v) for y,v in [(-wid/2,-.058),(wid/2,-.058),(wid/2,.058),(-wid/2,.058)]],key)
def mirror(x,y,z,s,paint,big=False):
    w=.24 if big else .197;h=.33 if big else .118
    rod((x-.039,s*(y-w*.88),z-.072),(x,s*y,z),.035,K)
    box((x,s*y,z),(.145,w,h),K,.045)
    if not low:
        box((x-.017,s*y,z+h*.17),(.13,w+.005,h*.68),paint,.037)
        box((x+.074,s*y,z),(.009,w*.85,h*.72),C)
        if not big:box((x-.083,s*y,z),(.009,w*.77,.012),D)
def seat(x,y,z,w=.47):
    box((x,y,z),(.48,w,.12),I,.04)
    box((x+.2,y,z+.29),(.14,w,.54),I,.04,-.12)
    box((x+.238,y,z+.64),(.12,w*.58,.17),K,.034)
def interior(x,z,w,back=True):
    # left-hand drive, front toward -X
    box((x-.68,0,z+.31),(.37,w*1.7,.19),K,.045)
    for s in sides:seat(x,s*w*.49,z)
    if back:box((x+.96,0,z+.23),(.34,w*1.69,.47),I,.063)
    hub=V((x-.418,-w*.49,z+.395))
    rod(hub,hub+V((-.24,0,-.13)),.048,K)
    path([hub+V((-.077*cos(i*pi/6),.17*sin(i*pi/6),.15*cos(i*pi/6))) for i in range(12)],.018,K,5,True)
    rod(hub+V((0,-.17,0)),hub+V((0,.17,0)),.036,K)
def shell(a,b,w,r,axles,bottom,top,paint,archtrim=False,taper=.07):
    # Lower body's sections follow the cutouts rather than covering the wheels
    rad=r+.056;count=8 if low else 14
    stations=[(-a,bottom),(-a+.13,bottom),(-a+.36,bottom),(-.23,bottom),(.36,bottom),(b-.36,bottom),(b-.13,bottom),(b,bottom)]
    stations=[p for p in stations if -a<=p[0]<=b and not any(abs(p[0]-ax)<rad+.041 for ax in axles)]
    for ax in axles:
        stations.extend([(ax-rad-.04,bottom),(ax+rad+.04,bottom)])
        stations.extend([(ax-rad*cos(j*pi/count),r+rad*sin(j*pi/count)) for j in range(count+1)])
    stations.sort()
    def Wd(x):return w-taper*(max(0,1-min(x+a,b-x)/.62))**2
    def edges(x,z):
        v=Wd(x);t=top(x);h=t-.12
        return [(v-.048,z),(v-.004,z+.037),(v-.017,z+.44*(h-z)),(v,h),(v-.026,t-.052),(v-.115,t-.006),(0,t+.021)]
    def ring(x,z):
        pts=edges(x,z)
        return [(x,-y,h) for y,h in pts]+[(x,y,h) for y,h in pts[-2::-1]]+[(x,Wd(x)-.28,z),(x,-Wd(x)+.28,z)]
    loft([ring(x,z) for x,z in stations],[paint]*12+[K]*3,False)
    for x,z in (stations[0],stations[-1]):
        pts=edges(x,z)
        for j in range(len(pts)-1):
            y0,h0=pts[j];y1,h1=pts[j+1]
            ps=[(x,-y0,h0),(x,y0,h0),(x,y1,h1)]
            if y1:ps.append((x,-y1,h1))
            poly(ps,paint)
    for s in sides:
        for ax in axles:
            arc=[(ax-rad-.04,bottom)]+[(ax-rad*cos(j*pi/count),r+rad*sin(j*pi/count)) for j in range(count+1)]+[(ax+rad+.04,bottom)]
            rows=[]
            for i,(x,z) in enumerate(arc):
                q=(min(count,max(i-1,0)))*pi/count;d=.047 if archtrim else .025
                rows.append([(x,s*(Wd(x)-.046),z),(x,s*(Wd(x)+.003),z+.012),(x-d*cos(q),s*(Wd(x)+.004),z+d*sin(q)+.022),(x-(d+.018)*cos(q),s*(Wd(x)-.014),z+(d+.014)*sin(q)+.03)])
            loft(rows,K if archtrim else paint,False,False)
            if not low:
                poly([(x,s*(w-.274),z) for x,z in arc],K)
    return Wd

# length width height wheelbase tire radius, six greenhouse stations, cowl, rear deck
carplan=[
(4.68,1.83,1.425,2.72,.326,(-1.13,-.48,-.13,.58,.93,1.67),.918,1.008),
(4.93,1.865,1.455,2.845,.332,(-1.18,-.425,-.055,.67,1.08,1.74),.952,1.02),
(4.87,1.86,1.46,2.84,.338,(-1.205,-.43,-.06,.66,1.035,1.70),.954,1.04),
(5.18,1.92,1.486,3.06,.357,(-1.15,-.47,-.12,.92,1.28,1.91),.973,1.037),
(4.39,1.826,1.59,2.645,.349,(-1.145,-.575,-.24,1.22,1.65,2.10),.988,1.087),
(4.81,1.917,1.735,2.82,.374,(-1.21,-.61,-.31,1.47,1.88,2.328),1.073,1.167),
(5.01,1.98,1.802,2.948,.394,(-1.236,-.72,-.4,1.72,2.08,2.435),1.127,1.187)]
def auto(i,p):
    l,width,H,wb,r,xs,h0,h1=carplan[i];w=width/2;a=l/2
    suv=i>=4;taxi=i==1;cop=i==2
    fx=-wb/2-.047;rx=fx+wb
    x0,x1,x2,x3,x4,x5=xs
    nose=h0-[.171,.156,.14,.132,.109,.098,.072][i]
    tail=h1-(.035 if suv else .068)
    top=lambda x:interp(x,[(-a,nose),(-a+.21,nose+.067),(-a+.55,nose+.106),(x0,h0),(x5,h1),(a,tail)])
    bot=.2 if suv else .149
    wd=shell(a,a,w,r,[fx,rx],bot,top,p,suv,.059 if suv else .083)
    sill=bot+.031
    for s in sides:
        box(((fx+rx)*.5,s*(w-.026),sill),(wb-2*r-.166,.086,.109 if suv else .069),K if suv else p,.017)
        if not low:box((-.05,s*(w+.018),sill+.027),(wb-2*r-.25,.009,.018),C if suv or i==3 else K)
    # Sloped roof rails. Front and rear screens are curved across their width.
    g=w-.072
    upper=w-(.184 if suv else .215)
    roof=[H-.155,H-.077,H-.047,H-.049,H-.1,H-.175]
    z0=h0-.022;z5=h1-.022
    def waist(x):return z0+(z5-z0)*(x-x0)/(x5-x0)
    def window(x,z,s,off=0):
        return (x,s*(g-(z-waist(x))*(g-upper)/(H-.07-(z0+z5)/2)+off),z)
    def pt(x,j,s):return window(x,roof[j],s)
    def row(j,base=False):
        x=xs[j];z=waist(x) if base else roof[j]
        cw=g if base else abs(pt(x,j,1)[1])
        sign=-1 if j<3 else 1
        return [(x+sign*(.121 if base else .078)*(1-u*u),cw*u,z+(.048 if base else .045)*(1-u*u)) for u in [-1,-.91,-.47,0,.47,.91,1]]
    for j,k in ((0,1),(5,4)):
        startrow=row(j,True);end=row(k)
        def morph(t):
            return [V(a1).lerp(V(b1),t)+V(((-1 if j==0 else 1)*.042*sin(pi*t),0,.023*sin(pi*t))) for a1,b1 in zip(startrow,end)]
        loft([morph(0),morph(.057)],B,False,False)
        loft([morph(.057),morph(.55),morph(.95)],[p,G,G,G,G,p],False,False)
        loft([morph(.95),morph(1)],p,False,False)
        if not low and j==0:
            for u,v in [(1,3),(3,5)]:
                path([morph(.08)[u]+V((-.008,0,.006)),morph(.112)[u+1]+V((-.008,0,.006)),morph(.135)[v]+V((-.008,0,.006))],.009,K)
    loft([row(j) for j in range(1,5)],p,False,False)
    split=.184 if i!=3 else .146
    back=rx-.13
    for s in sides:
        # glass band, bright surround and pillars
        knots=[(x0,waist(x0)),(x1,roof[1]),(x2,roof[2]),(x3,roof[3]),(x4,roof[4]),(x5,waist(x5))]
        outer=[window(x,z,s) for x,z in knots]
        poly(outer,p)
        path(outer[:-1]+[outer[-1]],.026,p,6)
        def skyline(x):return interp(x,knots)
        def win(x,z,off=.009):return window(x,z,s,off)
        def up(x):return skyline(x)-.032
        front=x0+.14
        last=x5-(.23 if suv else .335)
        ends=[(front,waist(front)+.012),(x1+.06,up(x1)-.003),(x2,up(x2)),(x3,up(x3)),(min(x4,last-.04),up(min(x4,last-.04))),(last,waist(last)+(.075 if suv else .045)),(last-.036,waist(last)+.009)]
        pol=[win(x,z) for x,z in ends]
        poly(pol,G)
        path(pol,.016,B,5,True)
        if not low:
            path([win(x,z,.021) for x,z in ends],.008,C if i in (1,3,5,6) else K,5,True)
        for base,shift,sz in [(split,-.027,.117),(back,.057,.078 if suv else .028)]:
            def glassroof(x):return interp(x,ends[:-1])
            poly([win(x,z,.019) for x,z in [(base-sz/2,waist(base)),(base+sz/2,waist(base)),(base+shift+sz/2,glassroof(base+shift)),(base+shift-sz/2,glassroof(base+shift))]],K)
        if not low:
            for x in (split-.155,back-.128):
                box((x,s*(w-.006),waist(x)-.137),(.173,.041,.037),C if i in (1,3,5,6) else p,.014)
                box((x-.012,s*(w-.002),waist(x)-.152),(.111,.029,.023),K)
            for x,end in [(fx+r+.145,fx+r+.172),(split,split-.05),(back,rx-r-.109)]:
                pts=[(x,s*(w-.04),waist(x)+.002),(x,s*(w+.003),waist(x)-.097)]
                if x==back:pts.append((x-.076,s*(w+.001),r*2+.112))
                pts+=[(end,s*(w-.012),.51),(end,s*(w+.001),bot+.073)]
                path(pts,.0047,K)
            path([(x,s*(wd(x)-.027),top(x)-.052) for x in [-a+.24,fx,split,rx,a-.28]],.006,p)
            path([(x,s*(wd(x)-.126),top(x)-.002) for x in [-a+.08,-a+.21,-a+.55,x0]],.005,K)
        mirror(x0+.277,g+.136,waist(x0)+.03,s,p)
        if suv and not low:
            path([(x1+.14,s*(upper-.079),roof[1]+.014),(x2,s*(upper-.079),H+.018),(x3,s*(upper-.079),H+.018),(x4,s*(upper-.079),roof[4]+.015)],.025,C if i==5 else K,6)
        if cop or taxi:
            # livery follows the side waist
            def vinyl(x,z):return (x,s*(w+.004),z)
            if cop:
                for x,y in [(fx+.25,rx-.36)]:
                    poly([vinyl(x,.772),vinyl(y,.78),vinyl(y+.3,.918),vinyl(x-.14,.858)],U)
                    poly([vinyl(x-.14,.862),vinyl(y+.3,.922),vinyl(y+.31,.942),vinyl(x-.18,.889)],Y)
                decal([(x,s*(w+.006),z) for x,z in [(-.69,.665),(.064,.665),(.064,.851),(-.69,.851)]],'police',s==1)
            else:
                decal([vinyl(x,z) for x,z in [(-.527,.545),(-.044,.545),(-.044,.705),(-.527,.705)]],'cab',s==1)
                decal([vinyl(x,z) for x,z in [(-.96,.383),(.91,.383),(.91,.435),(-.96,.435)]],'check')
    if taxi:
        box((.02,0,H+.087),(.19,.433,.18),Y,.039)
        for s in sides:decal([(.02+s*.096,s*y,H+z) for y,z in [(-.18,.027),(.18,.027),(.18,.154),(-.18,.154)]],'taxi')
    if cop:
        box((0,0,H+.038),(.23,1.15,.062),K,.021)
        for s in sides:
            box((0,s*.374,H+.11),(.211,.432,.098),'Beacon' if s==1 else 'Flare',.032)
        box((0,0,H+.1),(.20,.312,.082),D,.014)
    if suv:
        box((x4+.117,0,H-.081),(.34,upper*2+.034,.078),p,.027)
        box((x4+.288,0,H-.088),(.012,.465,.029),R)
    if not low:
        box((x3-.184,0,H+.034),(.143,.063,.067),p,.024,-.23)
    finish(code+' · Coachwork')
    if not low:
        interior(.005,.429 if not suv else .582,w)
        finish(code+' · Cabin')
    fascia(i,a,w,nose,tail,p,bot)
    finish(code+' · Lamps and fascia')
    round_ends(a,w,.115 if suv else .176)
    for x in (fx,rx):
        for s in sides:wheel(x,s*(w-(.128 if suv else .117)),r,.239 if suv else .213,i)
def fascia(i,a,w,n,t,p,bot):
    suv=i>=4
    v=w-(.059 if suv else .083)
    def panel(shape,m,s=1,d=.023,back=False):
        u=1 if back else -1
        slab([(u*(a+d),s*y,z) for y,z in shape],(-u*.023,0,0),m)
    def band(y,z,w1,h,m,d=.025,back=False):
        box(((1 if back else -1)*(a+d-.017),y,z),(.034,w1,h),m,0)
    for rear in (0,1):
        band(0,bot+.022,v*1.93,.109,K,.034,rear)
        band(0,bot+.081,v*1.78,.025,A if suv or i==3 else p,.05,rear)
    # Signature grille geometry
    z=bot+.113
    high=n-(.155 if i in (1,4) else .053)
    if i==3:high=n-.017
    upper=[.704,.681,.428,.526,.548,.573,.534][i]
    base=[.411,.764,.636,.37,.493,.511,.507][i]
    if i==2:high=n-.109
    for s in sides:
        panel([(0,z),(.94*base,z),(base,z+.057),(upper,high-.037),(upper-.038,high),(0,high)],B,s)
        if not low:
            path([(-a-.031,s*y,h) for y,h in [(0,z),(.94*base,z),(base,z+.057),(upper,high-.037),(upper-.038,high),(0,high)]],.012,C if i in (0,3,5,6) else K)
        if i in (1,2,4,6):
            decal([(-a-.027,s*y,h) for y,h in [(0,z+.031),(base-.061,z+.031),(upper-.055,high-.056),(0,high-.056)]],'grill')
        if i in (0,3,5) and not low:
            for j in range(1,8 if i!=3 else 11):
                frac=j/(8 if i!=3 else 11)
                height=z+(high-z)*frac
                length=base+(upper-base)*frac-.035
                band(s*length/2,height,length,.008 if i!=3 else .015,C if i==3 else A,.032)
        if i in (4,5,6):
            panel([(.596,n-.407),(v-.04,n-.429),(v-.011,n-.117),(.61,n-.089)],B,s)
            for j in range(2 if not low else 1):
                h=n-.179-j*.11
                band(s*(v+.59)/2,h,v-.666,.078,A,.044)
                band(s*(v+.59)/2,h,v-.699,.046,D,.053)
            if i==6:band(.62*s,n-.272,.029,.382,D,.052)
        else:
            panel([(.427,n-.092),(.523,n-.17),(v-.038,n-.144),(v-.024,n-.019),(.518,n-.042)],B,s,.041)
            if not low:
                for j in range(3):
                    y=.557+j*.085
                    band(s*y,n-.105,.072,.061,A,.053)
                    band(s*y,n-.101,.053,.037,D,.064)
            if i==3:band(.656*s,n-.151,.318,.017,D,.061)
            panel([(.534,z),(.751,z+.003),(v-.025,n-.229),(.693,n-.245)],K,s)
            if not low:band(s*.717,z+.069,.079,.022,D,.043)
        panel([(.453,n-.063),(v-.044,n-.041),(v-.033,n-.015),(.5,n-.036)],D,s,.067)
        if not low:
            # swept returns along front quarter
            for k,h,m in [(-1,n,D),(1,t,R)]:
                path([(k*(a+.013),s*(v-.048),h-.076 if k>0 else h-.039),(k*(a-.103),s*(v+.008),h-.063 if k>0 else h-.012),(k*(a-.363),s*(w-.012),h+.007 if k<0 else h-.058)],.012 if k<0 else .021,m,5)
        panel([(.38,t-.193),(.807,t-.16),(v-.031,t-.055),(.36,t-.054)],B,s,.026,True)
        panel([(.417,t-.143),(.788,t-.13),(v-.052,t-.073),(.404,t-.072)],R,s,.039,True)
        band(s*.648,t-.091,.287,.012,'Flare',.05,True)
        if suv:band(s*(v-.07),t-.2,.079,.253,R,.043,True)
        band(s*.656,bot+.145,.194,.031,R,.023,True)
        if not low and i in (2,3,5):band(s*.6,bot+.009,.168,.067,C,.064,True)
    if i in (1,2,4,5):
        band(0,n-.045,1.12,.066,B,.04)
        band(0,n-.043,1.043,.019,D,.058)
    if i in (0,1,4,6):band(0,t-.093,.885,.042,R,.032,True)
    if not low:
        for s in sides:
            cyl((s*(a+.059),0,(high-.052) if s<0 else t-.204),.043,.014,C,X,8)
            cyl((s*(a+.069),0,(high-.052) if s<0 else t-.204),.026,.011,K,X,6)
    for s in sides:plate(s*(a+.059),t-.326 if s==1 else z+.138,s,'hire' if i==1 else 'plate')
