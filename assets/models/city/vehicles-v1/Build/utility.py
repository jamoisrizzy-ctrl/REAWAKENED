def sideMark(s,x,y,z,l,h,key):
    decal([(x+u,s*y,z+v) for u,v in [(-l/2,-h/2),(l/2,-h/2),(l/2,h/2),(-l/2,h/2)]],key,s==1)
def endMark(s,x,z,l,h,key):
    decal([(x,s*u,z+v) for u,v in [(-l/2,-h/2),(l/2,-h/2),(l/2,h/2),(-l/2,h/2)]],key)
def serviceWheels(w,r,fx,rx,dual=False):
    for x in (fx,rx):
        for s in sides:
            wide=.257 if r>.4 else .203
            wheel(x,s*(w-wide/2-.023),r,wide,8 if dual else 0)
def utility(i,p):
    if i in (7,8):bus(i,p)
    elif i in (9,10):truck(i,p)
    else:van(i,p)
def bus(i,p):
    short=i==8
    a=4.51 if short else 5.49;w=1.213 if short else 1.246
    H=2.89 if short else 3.075;fx=-a+(2.06 if short else 2.61);rx=a-(2.5 if short else 3.05)
    r=.431 if short else .477
    h=1.28
    shell(a,a,w,r,[fx,rx],.235,lambda x:h,p,True,.044)
    # lower glass skirt, upper and lower banding, rounded cap
    def section(z,x,y,u):
        d=.121
        return [(x,-y+d,z),(x+d,-y,z),(u-d,-y,z),(u,-y+d,z),(u,y-d,z),(u-d,y,z),(x+d,y,z),(x,y-d,z)]
    rings=[section(z,-a+x,w-y,a-b) for z,x,y,b in [(1.18,.001,.018,.0),(1.33,.003,0,0),(H-.35,.145,0,.015),(H-.155,.21,.033,.042),(H-.053,.281,.107,.093),(H,.398,.19,.2)]]
    loft(rings[:4],B)
    loft(rings[3:],W if short else p)
    box((.68,0,H+.132),(a*.86,1.64,.315),W,.132)
    box((-a+.969,0,H+.035),(.59,.77,.097),A,.039)
    if not low:
        for s in sides:
            box((.67,s*.819,H+.131),(a*.655,.023,.131),K)
            for j in range(3):box((.67,s*.835,H+.09+j*.039),(a*.65,.012,.01),A)
        for j in range(2):cyl((-.05+j*1.3,0,H+.295),.489,.038,K,Z,16)
    door1=(-a+.28,-a+1.37)
    door2=(.03,1.31) if not short else (-.27,.807)
    for s in sides:
        doors=[door1,door2] if s==1 else []
        spans=[(-a+.165,a-.235)] if not doors else [(door1[1],door2[0]),(door2[1],a-.235)]
        for x0,x1 in spans:
            n=round((x1-x0)/1.29)
            for j in range(n):
                leng=(x1-x0)/n;mid=x0+leng*(j+.5)
                box((mid,s*(w+.002),(1.333+H-.312)/2),(.996*leng-.056,.012,H-.312-1.333),G)
                if not low:
                    box((mid,s*(w+.011),H-.652),(leng-.038,.015,.031),B)
                    box((mid-.091,s*(w+.011),H-.478),(.025,.014,.347),B)
            mid=(x0+x1)/2
            box((mid,s*(w+.003),1.113),(x1-x0,.022,.197),W)
            box((mid,s*(w+.003),.972),(x1-x0,.022,.037),Y if short else 'Glacier')
            if not low:
                for j in range(n):
                    x=x0+leng*(j+.54)
                    if min(abs(x-ax) for ax in (fx,rx))<r+.07:continue
                    box((x,s*(w-.003),.61),(.014,.024,.642),K)
                    box((x+.123,s*(w+.008),.813),(.124,.022,.046),K)
        for x0,x1 in doors:
            mid=(x0+x1)/2;leng=x1-x0;high=H-.262
            box((mid,s*(w+.015),(high+.224)/2),(leng,.056,high-.224),B)
            for j in sides:
                x=mid+j*leng*.247
                box((x,s*(w+.048),(high+.396)/2),(leng*.434,.013,high-.566),G)
                box((x,s*(w+.056),1.411),(leng*.437,.013,.038),K)
                if not low:
                    box((x,s*(w+.051),.319),(leng*.44,.013,.056),Y)
                    box((x,s*(w+.062),1.032),(.039,.022,.302),A)
            box((mid,s*(w+.065),.239),(leng,.123,.067),A)
        sideMark(s,-.955,w+.022,.734,1.29,.37,'bus'+str(int(short)))
        sideMark(s,rx,w+.019,1.112,.566,.181,'city')
        sideMark(s,-a+1.965,w+.018,1.638,.74,.358,'num'+str(int(short)))
        for x in (-a+.235,fx+.656,rx-.69,a-.42):
            box((x,s*(w+.004),.439),(.137,.032,.046),O,.008)
        for j in range(4 if not low else 1):
            box((a-.972,s*(w+.005),.573+j*.082),(1.205,.018,.053),K)
        # hanging mirrors
        path([(-a+.247,s*(w-.061),H-.223),(-a-.19,s*(w+.126),H-.218),(-a-.227,s*(w+.18),H-.58)],.032,K,6)
        box((-a-.232,s*(w+.18),H-.681),(.166,.23,.46),K,.044)
        box((-a-.145,s*(w+.18),H-.686),(.019,.186,.387),A)
    # full-width windshield and LED headsign
    def front(y,z):return (-a-.028+.094*(z-1.31),y,z)
    def panel(x0,x1,z0,z1,m):poly([front(y,z) for y,z in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]],m)
    panel(-w+.179,w-.179,1.321,H-.723,G)
    decal([front(y,z) for y,z in [(-1,H-.655),(1,H-.655),(1,H-.373),(-1,H-.373)]],'line'+str(int(short)),True)
    box((a+.015,0,H-1.012),(.037,2.02,1.203),G)
    endMark(1,a+.039,H-.642,.718,.309,'num'+str(int(short)))
    if not low:
        for s in sides:
            path([V(front(y+s*.48,z))+V((-.026,0,0)) for y,z in [(.34,1.266),(-.146,1.479),(-.38,1.51)]],.019,K)
            box((-a-.041,s*.54,1.479),(.038,.752,.031),K)
    finish(code+' · Saloon')
    for s in sides:
        box((-a-.018,s*.912,.708),(.089,.37,.506 if not short else .312),B,.039)
        box((-a-.074,s*.918,.804),(.037,.297,.062),D,.014)
        for j in range(2):
            cyl((-a-.073,s*(.837+.158*j),.667),.066,.053,C,X,10)
            cyl((-a-.104,s*(.837+.158*j),.667),.05,.037,D,X,10)
        box((-a-.064,s*.933,.523),(.047,.253,.038),O)
        box((a+.029,s*1.008,.816),(.085,.231,.694),B,.034)
        for j,lens in enumerate([R,D,O,R]):
            box((a+.078,s*1.008,.612+j*.142),(.021,.171,.098),lens)
        box((s*(a+.014),0,.313),(.117,2.274,.146),K,.033)
        plate(s*(a+.085),.477,s,'hire')
        if not low:
            for j in range(5):
                box((s*(a+.027),0,.67+.059*j),(.064,1.293,.028),B)
        box((-a-.026,s*.924,H-.183),(.044,.167,.054),O)
    box((-a-.029,0,1.136),(.057,2.246,.069 if short else .035),D if short else C)
    finish(code+' · Bumpers')
    round_ends(a,w,.064)
    if not low:
        seat(-a+1.03,-.659,.79)
        box((-a+.39,-.571,1.135),(.31,.86,.245),K,.037)
        for j in range(4):
            for s in sides:box((-.81+j*1.09,s*.777,1.36),(.133,.765,.696),I,.05)
        finish(code+' · Cabin')
    serviceWheels(w,r,fx,rx,True)
def truck(i,p):
    freight=i==9;a=2.571;w=.873;r=.32;fx=-1.436;rx=1.241
    shell(a,-.678,w,r,[fx],.221,lambda x:.985,p,False,.047)
    # cab-over engine, angled screen, stepped doors
    H=1.956
    def outline(x,y,b,z):
        return [(x,-y+.099,z),(x+.093,-y,z),(b-.063,-y,z),(b,-y+.063,z),(b,y-.063,z),(b-.063,y,z),(x+.093,y,z),(x,y-.099,z)]
    loft([outline(x,y,b,z) for x,y,b,z in [(-a+.007,.817,-.709,.93),(-a+.048,.858,-.71,1.105),(-a+.394,.809,-.738,1.816),(-a+.473,.79,-.766,1.907),(-a+.576,.703,-.85,H)]],p)
    for s in sides:
        def side(x,z,d=.009):return (x,s*(.867-.063*(z-1.1)+d),z)
        pts=[side(x,z) for x,z in [(-2.378,1.103),(-2.049,1.805),(-.961,1.792),(-.961,1.183)]]
        poly(pts,G);path(pts,.025,B,5,True)
        if not low:
            rod(side(-1.92,1.138,.017),side(-1.92,1.798,.017),.016,B)
            path([(-2.389,s*.871,.319),(-2.38,s*.871,.951),side(-2.393,1.121),side(-2.083,1.844),side(-.893,1.848),(-.887,s*.874,.94),(-.887,s*.874,.312)],.005,K)
            box((-1.089,s*.876,1.036),(.158,.036,.063),K,.011)
        mirror(-2.231,.991,1.294,s,K,True)
        box((-2.203,s*.827,.242),(.486,.162,.083),K,.019)
        box((-a-.023,s*.649,.72),(.092,.305,.382),B,.041)
        for j,m in enumerate([O,A,D]):
            box((-a-.071,s*.651,.607+.105*j),(.047,.251,.076),m,.017)
        box((-a-.041,s*.669,.358),(.081,.176,.071),D,.014)
    def glass(y,z):return (-a+.023+.484*(z-1.1),y,z)
    pts=[glass(y,z) for y,z in [(-.734,1.077),(.734,1.077),(.684,1.8),(-.684,1.8)]]
    poly(pts,G);path(pts,.021,B,6,True)
    for s in sides:
        if not low:rod(glass(s*.38-.28,1.122),glass(s*.38+.25,1.172),.014,K)
    box((-a-.018,0,.753),(.076,.931,.231),K,.049)
    for j in range(3):box((-a-.071,0,.699+j*.063),(.053,.881,.019),C)
    box((-a-.019,0,.471),(.072,1.531,.192),K,.036)
    plate(-a-.075,.482,-1,'hire')
    finish(code+' · Cab')
    round_ends(a,w,.065)
    if not low:
        interior(-1.472,.772,w,False)
        finish(code+' · Cabin')
    box((.942,0,.463),(3.163,1.243,.304),K)
    box((.945,0,.766),(3.213,1.804,.132),A,.028)
    for s in sides:
        box((.017,s*.703,.473),(.822,.296,.317),K,.04)
        loft([[(rx+.384*cos(t),s*y,r+.384*sin(t)) for y in (.576,.886,.886)][:2]+[(rx+.41*cos(t),s*y,r+.41*sin(t)) for y in (.886,.576)] for t in [j*pi/10 for j in range(11)]],K)
        box((rx+.396,s*.761,.366),(.04,.268,.411),T)
        box((2.501,s*.663,.572),(.106,.393,.173),K,.023)
        for j,m in enumerate([D,R,O]):box((2.563,s*(.546+j*.113),.572),(.041,.107,.124),m)
        for x in (-.51,.699,1.77,2.398):box((x,s*.908,.764),(.116,.02,.046),O)
    box((2.461,0,.317),(.153,1.729,.123),A,.026)
    plate(2.535,.557,1,'hire')
    if freight:
        box((.956,0,1.733),(3.104,1.807,1.881),W,.047)
        for s in sides:
            for x in (-.582,2.49):box((x,s*.897,1.733),(.064,.059,1.85),A)
            for z in (.848,2.62):box((.955,s*.907,z),(3.111,.045,.067),C)
            box((.956,s*.905,1.202),(3.071,.013,.248),p)
            box((.956,s*.907,1.039),(3.077,.014,.044),Y)
            sideMark(s,.946,.906,1.941,2.395,.594,'express')
            sideMark(s,.946,.914,1.201,1.077,.208,'freight')
            box((2.515,s*.442,1.739),(.029,.871,1.801),A)
            box((2.536,s*.442,1.739),(.026,.809,1.727),W)
            if not low:
                rod((2.6,s*.238,.915),(2.6,s*.238,2.56),.023,C,8)
                for z in (1.055,1.673,2.34):box((2.582,s*.783,z),(.065,.185,.074),A)
        endMark(1,2.571,.809,1.632,.094,'stripe')
    else:
        box((.929,0,.839),(3.047,1.719,.028),I)
        for s in sides:
            box((.948,s*.874,1.011),(3.183,.073,.38),p,.02)
            for z in (.861,1.187):box((.948,s*.881,z),(3.201,.088,.042),A)
            if not low:
                for j in range(7):
                    x=-.503+j*.47
                    box((x,s*.918,1.015),(.072,.026,.303),p,.012)
                    box((x,s*.931,.856),(.129,.033,.046),A)
        for x in (-.561,2.496):box((x,0,1.011),(.073,1.693,.38),p,.019)
        for s in sides:rod((-.568,s*.791,1.167),(-.568,s*.791,1.911),.032,A)
        for j in range(3):rod((-.568,-.791,1.408+j*.249),(-.568,.791,1.408+j*.249),.029,A)
        endMark(1,2.54,.986,1.36,.114,'stripe')
    finish(code+' · Chassis and payload')
    serviceWheels(w,r,fx,rx,True)
def van(i,p):
    cargo=i==12
    a=2.63;w=.988;H=2.008;r=.348
    fx=-1.625;rx=1.65
    def top(x):return interp(x,[(-a,.927),(-2.26,1.038),(-1.9,1.064),(2.63,1.096)])
    shell(a,a,w,r,[fx,rx],.194,top,p,True,.065)
    # tall one-box MPV
    def contour(x,y,z,offset):
        return [(x-.114*(1-u*u),y*u,z+offset*(1-u*u)) for u in (-1,-.925,-.5,0,.5,.925,1)]
    c=[contour(*arg) for arg in [(-2.206,.894,1.019,.047),(-2.102,.882,1.162,.055),(-1.522,.826,1.841,.066),(-1.379,.814,1.923,.052),(-1.058,.825,1.968,.04),(2.283,.843,1.968,.04),(2.525,.88,1.858,.046),(2.587,.916,1.038,.045)]]
    loft(c[:2],B,False,False)
    loft(c[1:4],[p,G,G,G,G,p],False,False)
    loft(c[3:7],p,False,False)
    loft(c[6:],[p,G,G,G,G,p] if not cargo else p,False,False)
    for s in sides:
        def side(x,z,d=0):return (x,s*(.941-(z-1)*.117+d),z)
        edge=[row[-1 if s==1 else 0] for row in c]
        poly([side(x,z) for x,y,z in edge],p)
        for j in range(len(edge)-1):
            x,z=edge[j][0],edge[j][2];u,v=edge[j+1][0],edge[j+1][2]
            poly([edge[j],edge[j+1],side(u,v),side(x,z)],p)
        frame=[side(x,z,.011) for x,z in [(-2.046,1.116),(-1.411,1.837),(-1.259,1.878),(-.472,1.878),(-.472,1.121)]]
        poly(frame,G);path(frame,.024,B,5,True)
        rod(side(-1.518,1.133,.023),side(-1.332,1.85,.023),.019,B)
        if not cargo:
            for x0,x1 in ((-.424,1.023),(1.059,2.369)):
                pts=[side(x,z,.025) for x,z in [(x0,1.121),(x0,1.878),(x1-.031,1.878),(x1,1.812),(x1,1.121)]]
                poly(pts,G);path(pts,.021,B,5,True)
            box((.018,s*.974,.893),(4.136,.025,.044),C)
        else:
            pts=[side(x,z,.004) for x,z in [(-.376,1.21),(-.376,1.781),(2.188,1.781),(2.188,1.21)]]
            decal([pts[0],pts[3],pts[2],pts[1]],'express',s==1)
            box((.933,s*.979,.904),(2.683,.032,.098),U)
        mirror(-1.678,1.064,1.184,s,p)
        box((.02,s*.963,.207),(2.34,.112,.129),K,.032)
        if not low:
            for x in (-.658,-.204):box((x,s*.987,.997),(.173,.041,.044),C,.019)
            for x,d in [(-.443,-.453),(1.064,.991),(-1.342,-1.117)]:
                path([(d,s*.982,.266),(d,s*.976,.672),(x,s*.989,.936),side(x,1.094,.008)],.006,K)
            box((1.77,s*.975,1.025),(1.502,.024,.036),K)
        box((a-.016,s*.873,1.132),(.098,.101,1.314),B,.03)
        box((a+.036,s*.881,1.136),(.016,.075,1.137),R)
        for j in range(4):box((a+.048,s*.884,.841+j*.188),(.011,.074,.043),O if j==2 else 'Flare')
    box((2.463,0,1.922),(.332,1.796,.089),p,.037)
    box((a+.006,0,.273),(.078,1.827,.141),K,.018)
    plate(a+.043,.806,1,'hire' if cargo else 'plate')
    box((-a-.004,0,.489),(.108,1.543,.446),K,.047)
    box((-a-.018,0,.861),(.065,1.786,.094),B,.026)
    box((-a-.054,0,.878),(.019,1.711,.025),D)
    endMark(-1,-a-.066,.487,1.231,.34,'grill')
    for s in sides:
        box((-a-.039,s*.748,.531),(.079,.256,.338),B,.046)
        for j in range(3):box((-a-.085,s*.747,.449+.091*j),(.022,.201,.057),D if j else A)
    plate(-a-.098,.456,-1,'hire' if cargo else 'plate')
    finish(code+' · Monocoque')
    round_ends(a,w,.14)
    if not low:
        interior(-.919,.588,w,not cargo)
        if not cargo:box((1.263,0,.848),(.361,1.653,.692),I,.058)
        finish(code+' · Cabin')
    serviceWheels(w,r,fx,rx,cargo)
