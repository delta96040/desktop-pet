// Original 3D pets for the design mockups. One shared body and set of poses, many characters.
const NAMES=['','Shiba','Tabby','Little dragon','Slime','Ninja apprentice','Star crew','Gizmo hedgehog','Storm monk','Shift kid','Red panda','Penguin','Frog','Snack thief','Fixer','Thunder monk','Mothlight','Mossback','Star witch','Tiny knight','Mimic chest','Bolt','Sky pirate','Shy alien','Arcade ghost','Monkey King','Cheshire Cat','Dracula','Sherlock Holmes','Gertie','Ferris'];
const FS=`precision highp float;uniform vec2 R;uniform float T,Y,B,V;uniform int P;
vec3 hC;float bY,tilt,nod,shut,sq;vec3 hL,hR,fL,fR;
mat2 r2(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-4);}
float cap(vec3 p,vec3 a,vec3 b,float r,float s){vec3 q=p-a,d=b-a;float h=clamp(dot(q,d)/dot(d,d),0.,1.);return length(q-d*h)-mix(r,s,h);}
float tor(vec3 p,float a,float b){return length(vec2(length(p.xz)-a,p.y))-b;}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
vec2 U(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec2 S(vec2 a,vec2 b,float k){float h=clamp(.5+.5*(b.x-a.x)/k,0.,1.);return vec2(mix(b.x,a.x,h)-k*h*(1.-h),h>.5?a.y:b.y);}
void pose(){float t=T*2.;bY=0.;tilt=0.;nod=0.;sq=sin(t)*.012;shut=B;
 hL=vec3(-.50,.60,.14);hR=vec3(.50,.60,.14);fL=vec3(-.19,.10,.05);fR=vec3(.19,.10,.05);tilt=sin(t*.5)*.05;
 if(P==1){float w=T*7.;fL.z+=sin(w)*.26;fR.z-=sin(w)*.26;fL.y+=max(0.,cos(w))*.13;fR.y+=max(0.,-cos(w))*.13;hL.z-=sin(w)*.24;hR.z+=sin(w)*.24;bY=abs(sin(w))*.05;tilt=sin(w)*.06;}
 if(P==2){float w=abs(sin(T*4.5));bY=w*.16;fL.y+=w*.16;fR.y+=w*.16;hL=vec3(-.66,1.12+bY+sin(T*9.)*.04,.16);hR=vec3(.66,1.12+bY-sin(T*9.)*.04,.16);nod=-.12;shut=1.;}
// 4 sit, 5 held, 6 fall, 7 climb, 8 hang, 9 tap
 if(P==4){bY=-.24;fL=vec3(-.27,.11,.46);fR=vec3(.27,.11,.46);hL=vec3(-.33,.30,.34);hR=vec3(.33,.30,.34);tilt=sin(t)*.05;sq=sin(t)*.015;}
 if(P==5){float w=sin(T*5.);bY=.16;hL=vec3(-.60,1.02+w*.05,.18);hR=vec3(.60,1.02-w*.05,.18);fL=vec3(-.20,.12,.10+w*.14);fR=vec3(.20,.12,.10-w*.14);tilt=w*.06;nod=.05;}
 if(P==6){float w=sin(T*16.);bY=.16;hL=vec3(-.72,1.16+w*.07,.12);hR=vec3(.72,1.16-w*.07,.12);fL=vec3(-.36,.20-w*.04,.20);fR=vec3(.36,.20+w*.04,.20);nod=-.10;}
 if(P==7){float w=sin(T*5.);bY=.06+abs(w)*.03;hL=vec3(-.30,.98+w*.20,.56);hR=vec3(.30,.98-w*.20,.56);fL=vec3(-.18,.24-w*.12,.42);fR=vec3(.18,.24+w*.12,.42);nod=-.16;tilt=0.;}
 if(P==8){float w=sin(t);bY=.10;hL=vec3(-.66,1.90,.06);hR=vec3(.66,1.90,.06);fL=vec3(-.18+w*.06,.06,.08);fR=vec3(.18+w*.06,.06,.08);tilt=w*.07;}
 if(P==9){float w=sin(T*12.);hL=vec3(-.27,.56+max(0.,w)*.16,.46);hR=vec3(.27,.56+max(0.,-w)*.16,.46);nod=.12;tilt=0.;}
 if(P==3){bY=-.24;fL=vec3(-.26,.11,.46);fR=vec3(.26,.11,.46);hL=vec3(-.30,.38,.36);hR=vec3(.30,.38,.36);tilt=.16+sin(T*1.4)*.02;nod=.16;shut=1.;sq=sin(T*1.4)*.02;}
 
#if CH==4||CH==20||CH==24||CH==30
 if(P==3){bY=0.;sq=.035+sin(T*1.4)*.01;}
 if(P==4){bY=0.;sq=.022+sin(t)*.012;}
#endif
#if CH==9
 if(P==3||P==4){hL.y+=.16;hR.y+=.16;}
#endif
#if CH==29
 if(P==3)bY=-.14;
#endif
 hC=vec3(0.,1.40+bY+sq*1.5,.03);}
vec3 gH(){return P==3?vec3(.34,.47+sq,.74):vec3(sin(T*1.3)*.05,1.62+bY,.46);}
vec3 toH(vec3 p){vec3 q=p-hC;q.xy*=r2(tilt);q.yz*=r2(-nod);return q;}
// ids: 1 body 2 head 3 limbs 4 trim 5 dark 6 light 7 accent 8 skin 9 glow
vec2 body(vec3 p){vec3 q=p-vec3(0.,.62+bY,0.);
 vec2 d=vec2(ell(q,vec3(.37+sq,.44,.33+sq)),1.);
 vec3 s=vec3(.25,.86+bY,.02);
 d=S(d,vec2(min(cap(p,vec3(-s.x,s.yz),hL,.115,.125),cap(p,s,hR,.115,.125)),3.),.07);
 d=S(d,vec2(min(cap(p,vec3(-.17,.36+bY,.02),fL,.15,.135),cap(p,vec3(.17,.36+bY,.02),fR,.15,.135)),3.),.07);
 d=S(d,vec2(min(ell(p-fL-vec3(0.,-.01,.06),vec3(.14,.105,.18)),ell(p-fR-vec3(0.,-.01,.06),vec3(.14,.105,.18))),3.),.04);return d;}
float ax27(float x){return abs(x);}
float arc(vec3 p,vec3 a,vec3 b,vec3 c,float r,float s){float d=9.;vec3 q=a;for(int i=1;i<8;i++){float u=float(i)/7.;vec3 n=mix(mix(a,b,u),mix(b,c,u),u);d=min(d,cap(p,q,n,mix(r,s,u-.143),mix(r,s,u)));q=n;}return d;}
float ear(vec3 h,vec3 c,float a,vec3 r){vec3 q=vec3(abs(h.x),h.yz)-c;q.xy*=r2(a);float w=clamp(.5-q.y/(r.y*2.),.0,1.);q.x/=mix(.42,1.,w);return ell(q,r)*.6;}
vec2 map(vec3 p){vec3 h=toH(p);vec3 a=vec3(abs(h.x),h.yz),b=p-vec3(0.,bY,0.);
#if CH==4
 vec3 q=p-vec3(0.,bY*1.6,0.);float w=1.+sq*5.;vec2 d=vec2(max(ell(q-vec3(0.,.34,0.),vec3(.86*w,.84/w,.74*w)),-(q.y-.02)-.0)-.03,2.);
 vec3 k=q-vec3(.0,1.16/w,0.);d=S(d,vec2(cap(k,vec3(0.),vec3(.03,.2,0.),.045,.03),5.),.05);
 vec3 l=k-vec3(.17,.27,0.);l.xy*=r2(.45);d=U(d,vec2(ell(l,vec3(.17,.05,.10)),4.));l=k-vec3(-.12,.25,0.);l.xy*=r2(-.5);return U(d,vec2(ell(l,vec3(.14,.045,.09)),4.));
#elif CH==20
 vec3 q=b;float k=P==3?.06:(P==2?.75:.42+sin(T*2.)*.05);
 vec2 d=vec2(box(q-vec3(0.,.46,0.),vec3(.72,.36,.50),.07),1.);
 d=U(d,vec2(box(vec3(abs(q.x)-.50,q.y-.46,q.z),vec3(.065,.375,.52),.03),9.));
 vec3 l=q-vec3(0.,.83,-.46);l.yz*=r2(k);
 float cy=length(l.yz-vec2(-.04,.46))-.50;
 d=U(d,vec2(max(max(cy,.0-l.y),abs(l.x)-.73),1.));
 d=U(d,vec2(max(max(cy-.03,.0-l.y),abs(abs(l.x)-.50)-.065),9.));
 d=U(d,vec2(box(l-vec3(0.,.03,.98),vec3(.10,.10,.05),.03),9.));
 for(int i=0;i<5;i++){float x=(float(i)-2.)*.27;d=U(d,vec2(cap(q,vec3(x,.80,.40),vec3(x,.94,.40),.065,.015),6.));d=U(d,vec2(cap(l,vec3(x+.13,.03,.88),vec3(x+.13,-.10,.88),.06,.012),6.));}
 float w=sin(T*3.)*.04;d=U(d,vec2(min(cap(q,vec3(.22,.84,.0),vec3(.22,.86,.50),.13,.13),cap(q,vec3(.22,.86,.50),vec3(.25+w,.58,.66),.13,.11)),7.));
 return U(d,vec2(min(ell(q-vec3(-.36,.08,.18),vec3(.17,.12,.24)),ell(q-vec3(.36,.08,.18),vec3(.17,.12,.24))),5.));
#elif CH==24
 float fl=P==3?0.:sin(T*2.)*.05+.06;vec3 q=b-vec3(0.,fl,0.);float an=atan(q.x,q.z);
 float g=cap(q,vec3(0.,.60,0.),vec3(0.,1.22,0.),.60,.54);g=max(g,.30+.09*sin(an*7.+T*2.)-q.y);
 vec2 d=vec2(g*.8,2.);float up=P==2?.35:0.;vec3 a2=vec3(abs(q.x),q.yz);
 d=S(d,vec2(cap(a2,vec3(.50,.92,.10),vec3(.72,.84+up,.24),.12,.10),2.),.08);
 vec3 c=q-vec3(0.,1.38,-.02);float cone=min(cap(c,vec3(0.,.16,0.),vec3(.22,.62,-.05),.42,.17),cap(c,vec3(.22,.62,-.05),vec3(.62,.60,0.),.17,.05));
 d=U(d,vec2(max(cone,.04-c.y),4.));d=U(d,vec2(tor(c-vec3(0.,.12,0.),.47,.075),6.));
 return U(d,vec2(length(c-vec3(.68,.55,0.))-.115,9.));
#elif CH==29
 vec3 q=p-vec3(0.,.60+bY,-.12);vec2 d=vec2(ell(q,vec3(.50+sq,.42,.64)),1.);
 vec3 g=gH(),n0=vec3(0.,.72+bY,.26),n1=P==3?vec3(.10,.60,.66):vec3(0.,1.18+bY,.40);
 d=S(d,vec2(min(cap(p,n0,n1,.27,.19),cap(p,n1,g-vec3(0.,.06,.06),.19,.17)),1.),.10);
 d=S(d,vec2(ell(p-g,vec3(.37,.30,.36)),2.),.07);d=S(d,vec2(ell(p-g-vec3(0.,-.09,.20),vec3(.27,.18,.24)),2.),.07);
 float ly=P==3?.10:0.;vec3 l1=vec3(-.29,.42+bY,.22),l2=vec3(.29,.42+bY,.22),l3=vec3(-.29,.42+bY,-.44),l4=vec3(.29,.42+bY,-.44);
 float z1=P==3?.14:0.;vec3 f1=vec3(-.30,fL.y+.02,.22+fL.z*(P==3?.4:1.)),f2=vec3(.30,fR.y+.02,.22+fR.z*(P==3?.4:1.));
 vec3 f3=vec3(-.30,(P==3?.12:fR.y+.02),-.46+(P==3?0.:fR.z)),f4=vec3(.30,(P==3?.12:fL.y+.02),-.46+(P==3?0.:fL.z));
 d=S(d,vec2(min(min(cap(p,l1,f1,.17,.15),cap(p,l2,f2,.17,.15)),min(cap(p,l3,f3,.18,.15),cap(p,l4,f4,.18,.15))),3.),.07);
 float w=sin(T*2.)*.08;d=S(d,vec2(arc(p,vec3(0.,.58+bY,-.60),vec3(.40,.16+bY*.5,-1.0),vec3(1.0,.56+w,-.86),.24,.03),1.),.09);
 vec3 s=p-g-vec3(.12,-.20,.40);s.xy*=r2(-2.0);d=U(d,vec2(cap(s,vec3(0.,-.10,0.),vec3(0.,.30,0.),.022,.018),5.));
 vec3 e1=s-vec3(.08,.18,0.),e2=s-vec3(-.08,.26,0.),e3=s-vec3(0.,.38,0.);e1.xy*=r2(.8);e2.xy*=r2(-.8);
 return U(d,vec2(min(min(ell(e1,vec3(.10,.045,.035)),ell(e2,vec3(.10,.045,.035))),ell(e3,vec3(.045,.11,.035))),4.));
#elif CH==30
 vec3 q=p-vec3(0.,.56+bY*1.6-(P==3?.10:0.),0.),a2=vec3(abs(q.x),q.yz);vec2 d=vec2(ell(q,vec3(.80+sq,.46,.54)),2.);
 for(int i=0;i<5;i++){float u=float(i)*.36;vec2 n=vec2(sin(u),cos(u));d=S(d,vec2(cap(a2,vec3(n*vec2(.66,.36),-.04),vec3(n*vec2(.98,.64),-.06),.115,.02),2.),.03);}
 float up=P==2?.30+sin(T*9.)*.05:(P==3?-.34:sin(T*2.)*.03);vec3 k=vec3(1.02,.36+up,.26);
 d=S(d,vec2(cap(a2,vec3(.66,.02,.16),k-vec3(.02,.14,0.),.10,.10),3.),.05);
 vec3 c=a2-k-vec3(0.,.10,0.);c.xy*=r2(.15);float cl=ell(c,vec3(.21,.25,.15));vec3 v=c-vec3(-.02,.17,0.);cl=max(cl,-max(abs(v.x)*.95-(v.y+.12)*.55,-.12-v.y));
 d=U(d,vec2(cl*.85,3.));
 for(int i=0;i<3;i++){float z=(float(i)-1.)*.26,m=sin(T*7.+float(i)*2.+(q.x>0.?3.1:0.))*(P==1?.07:0.);d=S(d,vec2(cap(vec3(abs(p.x),p.yz),vec3(.42,.36+bY*1.2,z),vec3(.70+abs(z)*.2,.07+max(0.,m),z*1.5+m),.09,.05),3.),.04);}
 return d;
#else
 vec2 d=body(p);vec3 hr=vec3(.60,.52,.51);
#if CH==5||CH==8||CH==15||CH==9||CH==18||CH==22||CH==27||CH==28
 hr=vec3(.56,.52,.50);
#endif
#if (CH==6||CH==13||CH==14)
 float sh=ell(h-vec3(0.,.02,0.),vec3(.64,.60,.60));sh=max(sh,-ell(h-vec3(0.,-.01,.50),vec3(.47,.40,.42)));
 d=S(d,vec2(sh,2.),.05);d=U(d,vec2(ell(h-vec3(0.,-.03,.0),vec3(.50,.45,.44)),8.));
 vec3 hh=h-vec3(0.,.17,.03);d=U(d,vec2(max(ell(hh,vec3(.51,.36,.47)),-(h.y-.12-.10*sin(h.x*7.+1.))),5.));
 vec3 rr=h-vec3(0.,-.01,.395);d=U(d,vec2(length(vec2(length(rr.xy/vec2(1.14,1.))-.405,rr.z+dot(rr.xy,rr.xy)*.42-.04))-.035,7.));
 d=S(d,vec2(box(b-vec3(0.,.68,-.40),vec3(.27,.30,.15),.09),4.),.03);d=U(d,vec2(min(cap(b,vec3(.2,.9,-.42),vec3(.2,1.25,-.5),.02,.02),length(b-vec3(.2,1.28,-.5))-.05),7.));
 d=U(d,vec2(box(b-vec3(0.,.70,.31),vec3(.15,.09,.05),.03),4.));d=U(d,vec2(length(b-vec3(-.07,.70,.37))-.032,7.));d=U(d,vec2(length(b-vec3(.05,.70,.37))-.032,9.));
#else
 d=S(d,vec2(ell(h,hr),2.),.03);
#endif
#if CH==1
 d=S(d,vec2(ear(h,vec3(.36,.47,-.02),-.35,vec3(.20,.25,.11)),2.),.05);
 d=S(d,vec2(ell(h-vec3(0.,-.15,.43),vec3(.21,.145,.17)),6.),.07);
 vec3 t=b-vec3(.0,.62,-.42);d=S(d,vec2(length(vec2(length(t.zy)-.15,t.x))-.105,3.),.05);
 vec3 n=b-vec3(0.,.98,.04);n.yz*=r2(.12);d=U(d,vec2(tor(n,.30,.075),7.));d=U(d,vec2(ell(b-vec3(.20,.80,.33),vec3(.075,.15,.04)),7.));
#endif
#if CH==2
 d=S(d,vec2(ear(h,vec3(.36,.46,-.02),-.38,vec3(.20,.27,.10)),2.),.05);d=S(d,vec2(ell(a-vec3(.08,-.17,.46),vec3(.105,.08,.08)),6.),.04);
 float w=sin(T*2.)*.1;d=S(d,vec2(min(cap(b,vec3(0.,.34,-.28),vec3(.34,.30,-.52),.09,.085),cap(b,vec3(.34,.30,-.52),vec3(.56+w,.78,-.46),.085,.075)),3.),.06);
 d=U(d,vec2(tor(b-vec3(0.,.97,.03),.29,.045),7.));d=U(d,vec2(length(b-vec3(0.,.89,.35))-.075,9.));
#endif
#if CH==3
 d=S(d,vec2(ell(h-vec3(0.,-.16,.42),vec3(.29,.18,.23)),2.),.1);
 d=U(d,vec2(cap(a,vec3(.26,.42,-.05),vec3(.38,.72,-.16),.085,.025),6.));d=S(d,vec2(ell(a-vec3(.60,.08,-.05),vec3(.17,.085,.05)),7.),.04);
 d=S(d,vec2(min(cap(b,vec3(0.,.36,-.2),vec3(.30,.16,-.60),.17,.11),cap(b,vec3(.30,.16,-.60),vec3(.62,.30,-.62),.11,.04)),1.),.07);
 for(int i=0;i<4;i++){float f=float(i);d=U(d,vec2(ell(h-vec3(0.,.52-f*.17,-.22-f*.13+f*f*.02),vec3(.045,.11,.10)),7.));}
 vec3 w=vec3(abs(b.x),b.yz)-vec3(.50,.86,-.28);w.xy*=r2(.55+sin(T*3.)*.18);d=U(d,vec2(ell(w,vec3(.27,.17,.035)),7.));
#endif
#if CH==5
 d=S(d,vec2(length(h-vec3(0.,.52,-.16))-.13,2.),.05);
 vec3 n=h-vec3(0.,.22,0.);d=U(d,vec2(max(ell(h,hr+.03),abs(n.y+.10*h.z)-.075),7.));
 float f=sin(T*4.)*.05;d=U(d,vec2(min(cap(h,vec3(.40,.20,-.34),vec3(.78,.12+f,-.44),.06,.075),cap(h,vec3(.40,.18,-.34),vec3(.70,-.10-f,-.46),.055,.07)),7.));
 d=U(d,vec2(tor(b-vec3(0.,.56,0.),.345,.055),7.));d=U(d,vec2(cap(b,vec3(-.34,.36,-.34),vec3(.36,1.02,-.36),.045,.045),5.));
#endif
#if CH==7
 for(int j=0;j<3;j++)for(int i=0;i<4;i++){float u=(float(i)+.5*mod(float(j),2.))*.44,v=.50+float(j)*.55;vec3 n=vec3(sin(u)*1.,cos(u)*cos(v*.8),-sin(v)*cos(u)*1.);n=normalize(n);d=U(d,vec2(cap(a,n*.43,n*(.76-.04*float(j)),.125,.03),4.));}
 d=S(d,vec2(ell(h-vec3(0.,-.14,.44),vec3(.17,.12,.17)),6.),.08);d=U(d,vec2(length(h-vec3(0.,-.09,.62))-.055,5.));d=S(d,vec2(ell(a-vec3(.50,.26,.10),vec3(.11,.11,.06)),2.),.03);
 d=U(d,vec2(tor((b-vec3(0.,.62,.30)).xzy,.15,.032),7.));
 vec3 g=(h-vec3(-.34,.62,-.10))*1.25;g.xy*=r2(-.35);d=U(d,vec2(cap(g,vec3(0.,-.25,0.),vec3(0.,.2,0.),.022,.022),5.));d=U(d,vec2(max(ell(g-vec3(0.,.10,0.),vec3(.27,.23,.27)),.10-g.y),7.));
#endif
#if (CH==8||CH==15)
 vec3 c=h-vec3(0.,.09,-.05);d=U(d,vec2(max(ell(c,vec3(.60,.52,.54)),-(h.y-.13+.32*h.z-.10*abs(sin(h.x*9.)))),5.));
 vec3 q0=vec3(.10,.46,-.32),q1=vec3(.52,.62,-.40),q2=vec3(.42,.28,-.46),q3=vec3(.80,.36,-.44),q4=vec3(.76,.02+sin(T*3.)*.05,-.46);
 d=S(d,vec2(min(min(cap(h,q0,q1,.11,.10),cap(h,q1,q2,.10,.09)),min(cap(h,q2,q3,.09,.075),cap(h,q3,q4,.075,.015))),9.),.02);
 d=S(d,vec2(ell(a-vec3(.55,-.06,-.02),vec3(.07,.10,.06)),8.),.03);
 d=U(d,vec2(tor(b-vec3(0.,.54,0.),.35,.06),9.));d=U(d,vec2(ell(b-vec3(.22,.38,.32),vec3(.055,.17,.035)),9.));
 vec3 n=b-vec3(0.,1.,.03);for(int i=0;i<9;i++){float u=float(i)*.698;d=U(d,vec2(length(n-vec3(sin(u)*.30,-.05*cos(u),cos(u)*.30))-.07,7.));}
#endif
#if CH==9
 vec3 c=h-vec3(0.,.09,-.05);d=U(d,vec2(max(ell(c,vec3(.61,.55,.55)),-(h.y-.17+.34*h.z-.11*abs(sin(h.x*6.+1.2)))),5.));
 d=S(d,vec2(min(cap(h,vec3(-.05,.52,.0),vec3(.20,.78,.06),.13,.02),min(cap(h,vec3(-.22,.48,.05),vec3(-.16,.74,.12),.12,.02),cap(h,vec3(.25,.44,-.05),vec3(.50,.62,-.02),.12,.02))),5.),.06);
 d=S(d,vec2(ell(a-vec3(.55,-.06,-.02),vec3(.07,.10,.06)),8.),.03);
 d=S(d,vec2(tor(b-vec3(0.,.98,-.05),.31,.115),1.),.04);
 vec3 g=p-hR-vec3(.03,-.26,.06);d=U(d,vec2(ell(g,vec3(.125,.15,.125)),9.));d=U(d,vec2(min(box(g-vec3(0.,.15,0.),vec3(.12,.03,.12),.02),box(g+vec3(0.,.15,0.),vec3(.12,.03,.12),.02)),5.));d=U(d,vec2(length(vec2(length(g.xy-vec2(0.,.20))-.075,g.z))-.018,5.));
#endif
#if CH==10
 d=S(d,vec2(ell(a-vec3(.45,.40,-.02),vec3(.19,.19,.10)),6.),.03);d=S(d,vec2(ell(h-vec3(0.,-.16,.43),vec3(.20,.135,.15)),6.),.06);
 float w=sin(T*1.6)*.06;d=S(d,vec2(min(cap(b,vec3(0.,.38,-.26),vec3(.42,.34,-.50),.13,.18),cap(b,vec3(.42,.34,-.50),vec3(.74+w,.82,-.44),.18,.14)),4.),.05);
#endif
#if CH==11
 d=U(d,vec2(ell(h-vec3(0.,-.10,.54),vec3(.15,.075,.15)),7.));
 vec3 n=b-vec3(0.,.98,.04);d=U(d,vec2(tor(n,.31,.085),4.));d=U(d,vec2(ell(b-vec3(-.20,.78,.34),vec3(.085,.18,.045)),4.));
 vec3 c=h-vec3(0.,.12,-.02);d=U(d,vec2(max(ell(c,vec3(.63,.50,.55)),.20-h.y),4.));d=U(d,vec2(tor(h-vec3(0.,.22,-.02),.545,.075),6.));d=U(d,vec2(length(h-vec3(0.,.68,-.02))-.13,6.));
#endif
#if CH==12
 d=S(d,vec2(length(a-vec3(.32,.42,.10))-.215,2.),.06);
#endif
#if CH==13
 d=S(d,vec2(ear(h,vec3(.40,.54,-.04),-.38,vec3(.19,.22,.11)),2.),.06);
 vec3 g=p-hR-vec3(.03,.13,.12);d=U(d,vec2(ell(g,vec3(.19,.19,.055)),10.));
#endif
#if CH==14
 d=U(d,vec2(cap(h,vec3(0.,.44,.38),vec3(0.,.47,.56),.13,.12),4.));d=U(d,vec2(ell(h-vec3(0.,.48,.62),vec3(.105,.105,.07)),9.));
 vec3 g=p-hR-vec3(.0,.0,.12);d=U(d,vec2(cap(g,vec3(0.,-.14,0.),vec3(.07,.36,0.),.045,.045),10.));
 vec3 g2=g-vec3(.09,.47,0.);float cc=length(vec2(length(g2.xy)-.10,g2.z))-.045;d=U(d,vec2(max(cc,-(box(g2-vec3(.03,.13,0.),vec3(.05,.12,.2),.01))),10.));
#endif
#if CH==15
 for(int i=0;i<5;i++){float u=(float(i)-2.)*.62;vec3 e=h-vec3(sin(u)*.90,.08+cos(u)*.70,-.42);e.xy*=r2(u);d=U(d,vec2(ell(e,vec3(.17,.17,.09)),7.));d=U(d,vec2(ell(e-vec3(0.,0.,.045),vec3(.13,.13,.06)),6.));}
 for(int i=0;i<8;i++){float u=float(i)*.785;d=S(d,vec2(length(p-vec3(sin(u)*.46,.09+.03*sin(T*2.+float(i)),cos(u)*.40))-.19-.03*sin(float(i)*2.),10.),.06);}
#endif
#if CH==16
 float fl=sin(T*(P==2?9.:3.))*.16;vec3 w=vec3(abs(b.x),b.yz)-vec3(.28,.80,-.30);w.xz*=r2(-fl-.12);
 vec3 w1=w-vec3(.44,.30,0.);w1.xy*=r2(.55);d=U(d,vec2(ell(w1,vec3(.52,.32,.035)),7.));vec3 w2=w-vec3(.30,-.18,.0);w2.xy*=r2(-.6);d=U(d,vec2(ell(w2,vec3(.36,.22,.035)),4.));
 vec3 n1=vec3(.12,.44,.12),n2=vec3(.34,.80,.20);d=U(d,vec2(cap(a,n1,n2,.03,.022),4.));d=U(d,vec2(length(a-n2)-.085,9.));
 d=S(d,vec2(min(min(length(h-vec3(0.,.50,.16))-.15,length(a-vec3(.17,.47,.10))-.13),length(a-vec3(.32,.40,.02))-.12),6.),.04);
 for(int i=0;i<9;i++){float u=float(i)*.698;d=S(d,vec2(length(b-vec3(sin(u)*.28,.96,.04+cos(u)*.28))-.135,6.),.03);}
#endif
#if CH==17
 d=U(d,vec2(max(ell(h-vec3(0.,.03,-.03),vec3(.64,.57,.55)),.17+.07*sin(h.x*11.)+.05*sin(h.z*9.)-h.y),4.));
 vec3 m1=h-vec3(-.20,.50,.02),m2=h-vec3(.22,.50,-.05);
 d=U(d,vec2(min(cap(m1,vec3(0.),vec3(0.,.20,0.),.07,.055),cap(m2,vec3(0.),vec3(.03,.11,0.),.05,.045)),6.));
 d=U(d,vec2(min(max(ell(m1-vec3(0.,.20,0.),vec3(.23,.20,.23)),.18-m1.y),max(ell(m2-vec3(.03,.11,0.),vec3(.15,.13,.15)),.10-m2.y)),7.));
 d=U(d,vec2(ell(b-vec3(0.,.70,.30),vec3(.10,.12,.07)),9.));
 d=S(d,vec2(ell(vec3(abs(b.x),b.yz)-vec3(.32,.92,-.02),vec3(.20,.13,.19)),4.),.02);
#endif
#if CH==18
 float hair=max(ell(h-vec3(0.,-.06,-.08),vec3(.66,.64,.56)),-ell(h-vec3(0.,-.16,.46),vec3(.50,.40,.44)));hair=max(hair,h.y-.26);d=U(d,vec2(hair,10.));
 vec3 c=h-vec3(0.,.30,-.03);c.yz*=r2(-.10);d=U(d,vec2(ell(c,vec3(.86,.055,.80)),4.));
 d=S(d,vec2(max(min(cap(c,vec3(0.,.05,0.),vec3(.05,.45,-.04),.46,.20),cap(c,vec3(.05,.45,-.04),vec3(.28,.66,-.08),.19,.05)),.0-c.y),4.),.03);
 d=U(d,vec2(tor(c-vec3(0.,.09,0.),.475,.05),7.));
 d=S(d,vec2(max(ell(b-vec3(0.,.30,0.),vec3(.50,.42,.46)),.22-b.y),1.),.05);
 vec3 g=p-hR-vec3(.02,.0,.12);d=U(d,vec2(cap(g,vec3(0.,-.16,0.),vec3(.04,.36,0.),.03,.03),5.));
 vec3 s=g-vec3(.05,.52,0.);float an=mod(atan(s.x,s.y)+.6283,1.2566)-.6283,rr=length(s.xy);
 d=U(d,vec2(max(rr*(cos(an)+.95*abs(sin(an)))-.185,abs(s.z)-.05)*.6,9.));
#endif
#if CH==19
 d=U(d,vec2(tor((h-vec3(0.,.0,0.)).yxz,.535,.035),10.));
 d=U(d,vec2(min(cap(h,vec3(0.,.48,0.),vec3(0.,.80,-.16),.075,.14),cap(h,vec3(0.,.80,-.16),vec3(0.,.58,-.60),.14,.06)),7.));
 vec3 s=p-hL-vec3(-.05,.04,.15);d=U(d,vec2(max(ell(s-vec3(0.,.06,0.),vec3(.25,.36,.075)),s.y-.20),4.));
 vec3 g=p-hR-vec3(.02,0.,.12);d=U(d,vec2(cap(g,vec3(0.,.06,0.),vec3(.05,.60,0.),.05,.025),10.));d=U(d,vec2(min(cap(g,vec3(-.13,.06,0.),vec3(.14,.05,0.),.035,.035),cap(g,vec3(0.,.06,0.),vec3(0.,-.15,0.),.035,.045)),9.));
 d=S(d,vec2(ell(vec3(abs(b.x),b.yz)-vec3(.32,.90,0.),vec3(.17,.13,.18)),10.),.02);d=U(d,vec2(tor(b-vec3(0.,.46,0.),.36,.045),5.));
#endif
#if CH==21
 d=U(d,vec2(box(h,vec3(.60,.46,.46),.16),2.));d=U(d,vec2(box(b-vec3(0.,.64,0.),vec3(.37,.34,.30),.10),1.));
 d=U(d,vec2(ell(vec3(abs(b.x),b.yz)-vec3(.38,.90,0.),vec3(.19,.16,.19)),7.));
 d=U(d,vec2(ell(a-vec3(.61,.0,0.),vec3(.09,.17,.17)),7.));
 d=U(d,vec2(cap(h,vec3(.24,.42,-.06),vec3(.30,.76,-.10),.03,.025),10.));d=U(d,vec2(length(h-vec3(.30,.80,-.10))-.08,9.));
 d=U(d,vec2(ell(b-vec3(0.,.70,.29),vec3(.10,.10,.05)),9.));
#endif
#if CH==22
 vec3 c=h-vec3(0.,.06,-.06);d=U(d,vec2(max(ell(c,vec3(.61,.56,.55)),-(h.y-.05+.55*h.z)),5.));
 d=S(d,vec2(ell(a-vec3(.55,-.06,-.02),vec3(.07,.10,.06)),8.),.03);
 vec3 k=h-vec3(0.,.33,.0);float br=ell(k-vec3(0.,.34*k.x*k.x+.10*k.z*k.z,0.),vec3(.88,.07,.62));d=U(d,vec2(br*.8,4.));
 d=S(d,vec2(max(ell(k,vec3(.50,.44,.46)),-k.y),4.),.03);d=U(d,vec2(tor(k-vec3(0.,.07,0.),.475,.04),9.));
 vec3 f=k-vec3(.46,.30,-.06);f.xy*=r2(-.8);d=U(d,vec2(ell(f,vec3(.09,.27,.05)),7.));
 d=U(d,vec2(tor(b-vec3(0.,.98,.03),.30,.09),7.));d=U(d,vec2(tor(b-vec3(0.,.50,0.),.365,.05),5.));d=U(d,vec2(box(b-vec3(0.,.50,.37),vec3(.09,.075,.03),.02),9.));
#endif
#if CH==23
 vec3 n1=vec3(.20,.44,.02),n2=vec3(.32,.78,.06);d=S(d,vec2(cap(a,n1,n2,.05,.03),2.),.05);d=U(d,vec2(length(a-n2)-.095,9.));
 d=S(d,vec2(ell(a-vec3(.62,.02,-.04),vec3(.20,.10,.07)),2.),.05);
 vec3 c=b-vec3(0.,.62,-.08);float cp=max(ell(c,vec3(.50,.52,.44)),-ell(c-vec3(0.,-.10,.34),vec3(.30,.62,.42)));d=U(d,vec2(max(cp,.24-b.y),7.));
 d=U(d,vec2(tor(b-vec3(0.,.98,.02),.29,.075),7.));d=U(d,vec2(length(b-vec3(0.,.93,.34))-.07,9.));
#endif
#if CH==25
 d=S(d,vec2(ell(a-vec3(.60,.0,-.02),vec3(.14,.18,.07)),2.),.04);
 d=S(d,vec2(min(cap(h,vec3(-.06,.46,.06),vec3(-.12,.64,.10),.10,.02),cap(h,vec3(.06,.46,.06),vec3(.12,.68,.08),.10,.02)),2.),.05);
 d=U(d,vec2(max(ell(h,hr+.03),abs(h.y-.25)-.045),9.));d=U(d,vec2(ell(h-vec3(0.,.27,.48),vec3(.075,.095,.05)),7.));
 float w=sin(T*2.)*.04;d=U(d,vec2(arc(a,vec3(.16,.42,-.14),vec3(.30,1.02,-.26),vec3(.86,.62+w,-.44),.050,.016),7.));
 d=S(d,vec2(min(cap(b,vec3(0.,.34,-.28),vec3(-.40,.26,-.54),.075,.07),cap(b,vec3(-.40,.26,-.54),vec3(-.66-w,.74,-.50),.07,.065)),2.),.05);
 d=S(d,vec2(max(ell(b-vec3(0.,.36,0.),vec3(.47,.30,.43)),.21-b.y),10.),.02);d=U(d,vec2(tor(b-vec3(0.,.56,0.),.365,.05),7.));
 d=U(d,vec2(tor(b-vec3(0.,.98,.03),.30,.085),7.));
 vec3 g=p-hR-vec3(.02,0.,.13);d=U(d,vec2(cap(g,vec3(-.06,-.30,0.),vec3(.08,.62,0.),.042,.042),5.));d=U(d,vec2(min(cap(g,vec3(-.06,-.32,0.),vec3(-.045,-.20,0.),.058,.058),cap(g,vec3(.065,.52,0.),vec3(.08,.64,0.),.058,.058)),9.));
#endif
#if CH==26
 d=S(d,vec2(ear(h,vec3(.38,.44,-.02),-.48,vec3(.21,.25,.11)),2.),.06);d=S(d,vec2(ell(a-vec3(.30,-.18,.24),vec3(.28,.20,.24)),2.),.08);
 float w=sin(T*1.7)*.09;
 d=S(d,vec2(min(arc(b,vec3(0.,.34,-.26),vec3(.56,.10,-.56),vec3(.80+w*.5,.62,-.50),.12,.15),arc(b,vec3(.80+w*.5,.62,-.50),vec3(.94+w,.96,-.48),vec3(.62+w,1.04,-.48),.15,.10)),4.),.05);
 d=S(d,vec2(min(cap(h,vec3(0.,.46,.10),vec3(-.05,.66,.14),.09,.02),cap(h,vec3(.05,.46,.10),vec3(.12,.62,.14),.08,.02)),2.),.05);
#endif
#if CH==27
 vec3 c=h-vec3(0.,.07,-.05);d=U(d,vec2(max(ell(c,vec3(.61,.56,.54)),-(h.y-.27+.62*h.z-.16*smoothstep(.22,.0,ax27(h.x)))),10.));
 d=S(d,vec2(cap(a,vec3(.52,-.05,-.02),vec3(.72,.20,-.06),.085,.02),8.),.04);
 d=U(d,vec2(min(cap(a,vec3(.03,-.155,.49),vec3(.20,-.20,.44),.052,.045),cap(a,vec3(.20,-.20,.44),vec3(.31,-.32,.40),.045,.012)),10.));
 d=U(d,vec2(cap(a,vec3(.12,.085,.485),vec3(.33,.165,.41),.034,.018),5.));
 d=U(d,vec2(cap(a,vec3(.055,-.23,.45),vec3(.055,-.31,.45),.026,.006),6.));
 vec3 k=b-vec3(0.,.62,-.08);float cp=max(ell(k,vec3(.54,.54,.46)),-ell(k-vec3(0.,-.10,.34),vec3(.30,.64,.42)));d=U(d,vec2(max(cp,.20-b.y),5.));
 vec3 bb=vec3(abs(b.x),b.yz);d=U(d,vec2(min(cap(bb,vec3(.24,.96,-.18),vec3(.62,1.16,-.10),.13,.03),tor(b-vec3(0.,.98,-.04),.31,.085)),5.));
 d=U(d,vec2(ell(b-vec3(0.,.84,.31),vec3(.10,.14,.06)),6.));d=U(d,vec2(length(b-vec3(0.,.93,.36))-.045,7.));
#endif
#if CH==28
 vec3 c=h-vec3(0.,.04,-.05);d=U(d,vec2(max(ell(c,vec3(.60,.55,.53)),-(h.y-.06+.50*h.z)),5.));d=S(d,vec2(ell(a-vec3(.55,-.06,-.02),vec3(.07,.10,.06)),8.),.03);
 d=U(d,vec2(max(ell(h-vec3(0.,.17,-.02),vec3(.60,.47,.56)),.19-h.y),4.));
 vec3 v1=h-vec3(0.,.20,.44);v1.yz*=r2(-.22);vec3 v2=h-vec3(0.,.20,-.46);v2.yz*=r2(.22);
 d=S(d,vec2(min(ell(v1,vec3(.40,.05,.28)),ell(v2,vec3(.38,.05,.26)))*.9,4.),.03);
 d=S(d,vec2(ell(a-vec3(.40,.44,-.03),vec3(.17,.17,.21)),4.),.02);
 d=U(d,vec2(min(length(h-vec3(0.,.65,-.02))-.05,ell(a-vec3(.11,.68,-.02),vec3(.10,.055,.045))),7.));
 d=S(d,vec2(max(ell(b-vec3(0.,.62,-.01),vec3(.53,.46,.45)),.56-b.y),4.),.02);d=U(d,vec2(tor(b-vec3(0.,.99,.03),.30,.085),7.));
 vec3 g=p-hR-vec3(.03,.02,.17);d=U(d,vec2(cap(g,vec3(-.02,-.14,0.),vec3(.05,.14,0.),.04,.03),5.));
 vec3 k=g-vec3(.10,.33,0.);d=U(d,vec2(length(vec2(length(k.xy)-.17,k.z))-.03,9.));d=U(d,vec2(ell(k,vec3(.16,.16,.02)),10.));
#endif
 return d;
#endif
}
float E(vec2 p,vec2 r){return length(p/r)-1.;}
vec3 cB,cH,cL,c4,c5,c6,c7,c8,c9,c10;
void pal(){c5=vec3(.13,.12,.17);c6=vec3(1.,.95,.86);c8=vec3(.98,.77,.61);c9=vec3(1.,.80,.22);c4=vec3(.9);c7=vec3(.84,.22,.17);c10=vec3(.74,.78,.84);
#if CH==1
 cB=cH=cL=vec3(.95,.60,.27);
#elif CH==2
 cB=cH=cL=vec3(.55,.61,.71);c7=vec3(.16,.45,.47);
#elif CH==3
 cB=cH=cL=vec3(.24,.68,.60);c7=vec3(.97,.62,.28);
#elif CH==4
 cB=cH=cL=vec3(.42,.72,.40);c4=vec3(.20,.56,.30);c5=vec3(.24,.42,.22);
#elif CH==5
 cB=cL=cH=vec3(.24,.33,.56);
#elif CH==6
 cB=cH=cL=vec3(.95,.95,.97);c4=vec3(.60,.66,.76);c7=vec3(.93,.42,.22);c8=vec3(.72,.47,.32);
#elif CH==7
 cB=vec3(.95,.72,.30);cH=vec3(.99,.88,.66);cL=vec3(.95,.72,.30);c4=vec3(.52,.36,.33);c7=vec3(.90,.36,.30);
#elif CH==8
 cB=cL=vec3(.45,.56,.70);cH=c8;c7=vec3(.52,.24,.20);c9=vec3(.80,.90,1.);
#elif CH==9
 cB=cL=vec3(.93,.45,.38);c8=vec3(.86,.62,.45);cH=c8;c5=vec3(.36,.22,.17);c9=vec3(.55,.95,.88);
#elif CH==10
 cB=cH=vec3(.80,.38,.20);cL=vec3(.25,.16,.16);c4=cB;
#elif CH==11
 cB=cH=cL=vec3(.23,.30,.46);c7=vec3(.98,.66,.22);c4=vec3(.86,.27,.22);
#else
 cB=cH=cL=vec3(.45,.74,.36);
#endif
#if CH==13
 cB=cH=cL=vec3(.52,.32,.56);c4=vec3(.32,.20,.38);c7=vec3(.95,.74,.32);c8=vec3(.98,.80,.67);c5=vec3(.72,.33,.18);c10=vec3(.82,.56,.31);
#elif CH==14
 cB=cH=cL=vec3(.22,.58,.58);c4=vec3(.14,.34,.38);c7=vec3(.97,.55,.42);c8=vec3(.52,.33,.23);
#elif CH==15
 cB=cL=vec3(.30,.32,.46);cH=c8;c7=vec3(.80,.27,.20);c9=vec3(1.,.95,.62);c10=vec3(.86,.89,.96);
#elif CH==16
 cB=cH=vec3(.80,.62,.50);cL=vec3(.36,.30,.55);c7=vec3(.56,.47,.80);c4=vec3(.36,.30,.55);c6=vec3(1.,.97,.92);c9=vec3(.55,.95,.88);
#elif CH==17
 cB=cH=cL=vec3(.60,.61,.63);c4=vec3(.42,.60,.27);c7=vec3(.87,.33,.22);c9=vec3(.55,.95,.88);
#elif CH==18
 cB=cL=vec3(.27,.27,.47);cH=c8=vec3(.93,.72,.56);c4=vec3(.27,.27,.47);c10=vec3(.82,.42,.34);c7=c9;c5=vec3(.33,.21,.18);
#elif CH==19
 cB=vec3(.80,.28,.22);cH=cL=vec3(.74,.78,.84);c4=vec3(.20,.38,.58);c10=vec3(.60,.65,.73);c5=vec3(.36,.22,.17);
#elif CH==20
 cB=vec3(.62,.38,.22);c5=vec3(.30,.18,.13);c7=vec3(.93,.42,.45);c9=vec3(.97,.74,.28);
#elif CH==21
 cB=vec3(.95,.90,.80);cH=vec3(.95,.90,.80);cL=vec3(.42,.46,.54);c7=vec3(.93,.47,.24);c9=vec3(.55,.95,.98);
#elif CH==22
 cB=cL=vec3(.20,.47,.47);cH=c8=vec3(.68,.44,.30);c5=vec3(.20,.13,.13);c4=vec3(.20,.24,.36);c7=vec3(.84,.27,.21);c9=vec3(.97,.74,.28);
#elif CH==23
 cB=cH=cL=vec3(.70,.64,.88);c7=vec3(.96,.60,.44);c9=vec3(.80,.96,.55);
#elif CH==24
 cB=cH=cL=vec3(.93,.95,1.);c4=vec3(.28,.40,.62);
#elif CH==25
 cB=cL=vec3(.93,.70,.28);cH=vec3(.58,.35,.21);c7=vec3(.80,.22,.17);c8=vec3(.98,.80,.64);c9=vec3(1.,.80,.26);c10=vec3(.94,.60,.26);c5=vec3(.30,.13,.12);
#elif CH==26
 cB=cH=cL=vec3(.36,.60,.58);c4=cB;c7=vec3(.93,.62,.36);
#elif CH==27
 cB=cL=vec3(.20,.19,.25);cH=c8=vec3(.93,.87,.82);c5=vec3(.17,.15,.21);c7=vec3(.66,.13,.16);c10=vec3(.93,.93,.95);
#elif CH==28
 cB=vec3(.46,.40,.32);cL=vec3(.55,.48,.36);cH=c8=vec3(.90,.70,.54);c4=vec3(.62,.54,.38);c5=vec3(.24,.17,.14);c7=vec3(.62,.20,.18);c9=vec3(.90,.70,.30);c10=vec3(.80,.92,.95);
#elif CH==29
 cB=cH=cL=vec3(.90,.87,.79);c4=vec3(.47,.62,.33);c5=vec3(.36,.30,.20);
#elif CH==30
 cB=cH=vec3(.95,.45,.20);cL=vec3(.86,.35,.15);
#endif
}
vec3 face(vec3 c,vec3 h){if(h.z<.05)return c;vec2 e=vec2(abs(h.x),h.y);vec3 ink=vec3(.12,.10,.15);float ey=-.05,ex=.235;
#if (CH==6||CH==13||CH==14)
 ex=.20;ey=-.06;
#endif
#if CH==12
 ex=.32;ey=.46;if(E(e-vec2(ex,ey),vec2(.15,.15))<0.)c=vec3(1.);
#endif
 vec2 r=vec2(.076,.104);vec2 q=e-vec2(ex,ey);
 if(shut>.5){float k=abs(length(q-vec2(0.,-.045))-.085);if(k<.017&&q.y>-.045)c=ink;}
 else{if(E(q,r)<0.)c=ink;vec2 g=vec2(h.x-(h.x<0.?-ex:ex),h.y-ey);if(length(g-vec2(-.024,.042))<.029)c=vec3(1.);if(length(g-vec2(.024,-.046))<.014)c=vec3(.8);}
 float cy=-.19;
#if CH==12
 cy=-.02;ex=.30;
#endif
 float bl=smoothstep(1.,.5,length((e-vec2(ex+.10,cy))/vec2(.085,.055)));c=mix(c,vec3(.96,.45,.42),bl*.55);
 vec2 m=vec2(abs(h.x),h.y+.21);
#if CH==26
 {float x=abs(h.x),y=h.y+.17,lo=1.35*x*x-.15,hi=.72*x*x-.01;if(x<.40&&y>lo-.018&&y<hi+.018)c=ink;if(x<.375&&y>lo&&y<hi)c=(fract(h.x*11.+.5)<.10||abs(y-(lo+hi)*.5)<.006)?vec3(.45,.40,.42):vec3(1.,.98,.90);if(E(vec2(h.x,h.y+.125),vec2(.05,.032))<0.)c=ink;return c;}
#endif
#if CH==27
 return c;
#endif
#if CH==1||CH==10
 m.y-=.01;
#endif
#if CH==11
 return c;
#endif
#if CH==12
 m.y=h.y-.02;if(abs(m.y-.9*m.x*m.x)<.016&&m.x<.26)c=ink;if(length(e-vec2(.04,.13))<.012)c=ink;return c;
#endif
#if CH==3
 m.y=h.y+.24;if(abs(m.y-1.4*m.x*m.x)<.014&&m.x<.17)c=ink;if(length(e-vec2(.07,-.08))<.018)c=ink;return c;
#endif
#if CH==5
 return c;
#endif
 if(P==2){float o=max(E(vec2(h.x,m.y),vec2(.085,.10)),m.y/.1);if(o<0.)c=mix(vec3(.62,.16,.16),vec3(.95,.45,.42),step(m.y,-.055));}
#if CH==1||CH==2||CH==7||CH==10
 else if(abs(length(vec2(m.x-.045,m.y))-.045)<.012&&m.y<0.)c=ink;
#else
 else if(abs(length(vec2(h.x,m.y-.02))-.06)<.014&&m.y<.0)c=ink;
#endif
#if CH==1||CH==2||CH==10
 if(E(vec2(h.x,h.y+.155),vec2(.05,.034))<0.)c=ink;
#endif
 return c;}
vec3 lamp(vec3 c,vec2 h,float ex,float ey,vec2 r){vec2 q=vec2(abs(h.x)-ex,h.y-ey);if(shut>.5){if(abs(length(q-vec2(0.,-.045))-.085)<.02&&q.y>-.045)c=c9;}else if(E(q,r)<0.)c=c9;return c;}
vec3 colr(vec3 p,float id){vec3 h=toH(p),b=p-vec3(0.,bY,0.);float ax=abs(h.x);vec3 c=cB;if(id>1.5)c=cH;if(id>2.5)c=cL;if(id>3.5)c=c4;if(id>4.5)c=c5;if(id>5.5)c=c6;if(id>6.5)c=c7;if(id>7.5)c=c8;if(id>8.5)c=c9;if(id>9.5)c=c10;
 if(id<1.5){
#if CH==1||CH==2||CH==3||CH==7||CH==11||CH==12||CH==10
  float s=E(b.xy-vec2(0.,.56),vec2(.25,.34));
#if CH==10
  c=mix(cB,cL,step(b.y,.72));
#else
  if(s<0.&&b.z>0.)c=c6;
#endif
#if CH==3
  if(s<0.&&b.z>0.&&fract(b.y*9.)<.12)c*=.88;
#endif
#endif
#if (CH==8||CH==15)
  if(b.z>0.&&abs(b.x-(b.y-.62)*.6)<.02&&b.y>.6)c*=.6;
#endif
#if CH==16
  if(fract(b.y*5.5)<.42)c=c6;
#endif
#if CH==9
  if(b.z>0.&&abs(b.x)<.012)c*=.65;if(b.z>0.&&length(vec2(abs(b.x)-.09,b.y-.80))<.022)c=c6;
#endif
 }else if(id<2.5){
#if CH==1
  if(h.z>0.&&(E(vec2(ax,h.y)-vec2(.20,-.26),vec2(.27,.21))<0.))c=c6;if(h.z>0.&&E(vec2(ax,h.y)-vec2(.20,.125),vec2(.062,.04))<0.)c=c6;if(h.z>0.&&E(vec2(ax-.385-(h.y-.52)*.25,h.y-.53),vec2(.075,.125))<0.)c=vec3(1.,.82,.68);
#endif
#if CH==2
  if(h.y>.22&&h.z>-.2&&(ax<.028||(abs(ax-.12)<.026&&h.y>.27)))c*=.62;if(ax>.44&&(abs(h.y+.02-ax*.1)<.02||abs(h.y+.12)<.02))c*=.62;if(h.z>0.&&E(vec2(ax-.385-(h.y-.52)*.25,h.y-.53),vec2(.07,.125))<0.)c=vec3(.97,.72,.70);
#endif
#if CH==17
  c*=1.-.16*smoothstep(.55,.75,sin(h.x*17.+sin(h.y*9.)*2.)*sin(h.y*15.+h.z*6.));
#endif
#if CH==23
  if(h.y>.18&&(length(h.xy-vec2(-.05,.36))<.055||length(h.xy-vec2(.10,.27))<.035||length(h.xy-vec2(-.17,.25))<.028))c*=.80;
#endif
#if CH==22
  if(h.z>0.&&(E(h.xy-vec2(.235,-.05),vec2(.135,.125))<0.||abs(h.y-.02-(h.x-.1)*.35)<.02))c=c5;
#endif
#if CH==25
  if(h.z>0.&&(E(vec2(ax,h.y)-vec2(.20,-.02),vec2(.25,.21))<0.||E(vec2(ax,h.y)-vec2(.0,-.22),vec2(.33,.21))<0.))c=c8;if(ax>.57&&h.z>-.03&&E(vec2(ax,h.y)-vec2(.63,.0),vec2(.08,.11))<0.)c=c8;
#endif
#if CH==26
  if(h.y>.20&&h.z>-.3&&(ax<.03||(abs(ax-.14)<.03&&h.y>.26)))c*=.60;if(ax>.46&&(abs(h.y-.04)<.024||abs(h.y+.09)<.024))c*=.60;if(h.z>0.&&E(vec2(ax-.41-(h.y-.50)*.30,h.y-.50),vec2(.07,.115))<0.)c=c7;
#endif
#if CH==4
  c=mix(c*.82,c*1.12,smoothstep(.1,1.1,p.y));
#endif
#if CH==5
  if(h.z>0.&&h.y<.135&&h.y>-.20+.10*ax*ax&&ax<.44)c=c8;
#endif
#if CH==10
  if(h.z>0.&&(E(vec2(ax,h.y)-vec2(.27,.13),vec2(.12,.055))<0.||E(vec2(ax,h.y)-vec2(.40,-.20),vec2(.13,.13))<0.))c=c6;if(h.z>0.&&abs(ax-.27-(-.12-h.y)*.3)<.04&&h.y<-.12&&h.y>-.36)c=vec3(.56,.22,.13);
#endif
#if CH==11
  if(h.z>0.&&(E(vec2(ax,h.y)-vec2(.20,-.10),vec2(.25,.28))<0.))c=c6;
#endif
 }else if(id<3.5){
#if CH==1||CH==2
  if(p.y<fL.y+.06&&(abs(p.x)<.36))c=mix(c,c6,1.);
#endif
#if CH==2
  if(p.z<-.3&&fract(b.y*6.)<.3)c*=.62;
#endif
#if CH==5||CH==9||CH==18||CH==22||CH==25||CH==27||CH==28
  if(min(length(p-hL),length(p-hR))<.135)c=c8;if(min(length(p-fL),length(p-fR))<.24&&p.y<fL.y+.08)c=c5;
#endif
#if (CH==8||CH==15)
  if(min(length(p-hL),length(p-hR))<.14)c=c8;if(p.y<min(fL.y,fR.y)+.07)c=c5;
#endif
#if (CH==6||CH==13||CH==14)
  if(min(length(p-hL),length(p-hR))<.14)c=c4;if(p.y<min(fL.y,fR.y)+.05)c=c4;
#endif
#if CH==7
  if(min(length(p-hL),length(p-hR))<.14)c=cH;if(abs(length(p-hL)-.16)<.018||abs(length(p-hR)-.16)<.018)c=c4;
#endif
#if CH==11
  if(p.y<.24&&abs(p.x)<.4)c=c7;
#endif
 }else if(id<4.5){
#if CH==10
  if(fract((b.y*.8+b.x)*4.2)<.42)c=vec3(.97,.80,.62);
#endif
#if CH==11
  if(fract(h.y*9.)<.18&&h.y>.2)c*=.86;
#endif
#if CH==26
  if(fract(b.y*3.1+b.x*1.6)<.38)c*=.60;
#endif
#if CH==28
  {vec3 z=h.y>.12?h:b;float u=fract((z.x+z.z*.4)*4.6),v=fract(z.y*4.6);if(u<.16)c*=.74;if(v<.16)c*=.74;}
#endif
#if CH==7
  c=mix(c,vec3(.93,.72,.52),smoothstep(.60,.74,length(h)));
#endif
 }
#if CH==20
 if(id<1.5&&abs(p.x)<.44&&p.y-bY<.80)c=face(c*(fract((p.y-bY)*3.6)<.05?.78:1.),vec3(p.x,p.y-.60-bY,p.z));
#elif CH==24
 float fl=P==3?0.:sin(T*2.)*.05+.06;if(id<2.5)c=face(c,vec3(p.x,p.y-1.12-bY-fl,p.z));if(id>3.5&&id<4.5&&fract((p.y+p.x*.4)*5.5)<.32)c=vec3(.97,.72,.30);
#elif CH==19
 if(id>1.5&&id<2.5&&h.z>0.){if(abs(h.y+.05)<.125&&ax<.43)c=lamp(vec3(.12,.11,.16),h.xy,.20,-.05,vec2(.062,.085));else if(h.y<-.24&&h.y>-.40&&ax<.24&&fract(ax*11.)<.3)c*=.45;}
 if(id<1.5&&b.z>0.&&(abs(b.x)<.035||abs(b.y-.72)<.035)&&length(b.xy-vec2(0.,.72))<.17)c=c6;if(id>3.5&&id<4.5){vec3 s=p-hL-vec3(-.05,.04,.15);if(abs(s.x)<.035||abs(s.y-.03)<.035)c=c6;}
#elif CH==21
 if(id>1.5&&id<2.5&&h.z>.3){vec2 s=abs(h.xy-vec2(0.,-.02))-vec2(.34,.18);float sd=length(max(s,0.))-.09;if(sd<0.){c=lamp(vec3(.12,.15,.22),h.xy,.20,.0,vec2(.06,.09));vec2 m=vec2(h.x,h.y+.10);if(abs(length(m)-.06)<.016&&m.y<0.)c=c9;}}
#elif CH==4
 if(id<2.5){vec3 f=(p-vec3(0.,.52+bY*1.6,0.));c=face(c,vec3(f.x,f.y+.02,f.z));}
#elif CH==29
 if(id<1.5&&p.y-bY<.46&&p.z>-.6)c*=.95;if(id>1.5&&id<2.5){vec3 g=(p-gH())*1.5;c=face(c,vec3(g.x,g.y-.06,g.z));}if(id>2.5&&id<3.5&&p.z>0.&&p.y<.10&&fract(p.x*9.)<.16)c=c5;
#elif CH==30
 if(id>1.5&&id<2.5){vec3 f=p-vec3(0.,.56+bY*1.6-(P==3?.10:0.),0.);c=face(c,vec3(f.x,f.y-.02,f.z));}
#elif CH==5
 if(id<2.5)c=face(c,h);
#else
 if((id>1.5&&id<2.5)||(id>5.5&&id<6.5)||(id>7.5&&id<8.5&&h.y>-.5&&length(h)<.75))c=face(c,h);
#endif
#if CH==13
 if(id>9.5){vec3 g=p-hR-vec3(.03,.13,.12);if(length(g.xy-vec2(-.06,.05))<.03||length(g.xy-vec2(.07,.07))<.028||length(g.xy-vec2(.02,-.06))<.03||length(g.xy-vec2(-.09,-.07))<.022)c=vec3(.30,.17,.12);}
#endif
#if CH==25
 if(id>9.5&&fract(b.y*5.5+sin(atan(b.x,b.z)*7.)*.35)<.30)c=c5;
#endif
#if CH==27
 if(id>4.5&&id<5.5){vec3 k=b-vec3(0.,.62,-.08);if(b.y<.92&&length(k/vec3(.54,.54,.46))<.96)c=c7;if(b.y>.90&&b.z>-.10+abs(b.x)*.05&&abs(b.x)>.34)c=c7;}
#endif
#if CH==16
 if(id>6.5&&id<7.5){float sp=length(vec2(abs(b.x)-.80,(b.y-1.16)*1.2));if(sp<.17)c=vec3(.97,.74,.45);if(sp<.09)c=c4;}
#endif
#if CH==17
 if(id>6.5&&id<7.5&&(length(h.xy-vec2(-.26,.80))<.04||length(h.xy-vec2(-.13,.83))<.03||length(h.xy-vec2(-.18,.74))<.028||length(h.xy-vec2(.25,.69))<.03))c=c6;
#endif
#if CH==22
 if(id>1.5&&id<2.5&&h.z>0.&&E(h.xy-vec2(.235,-.05),vec2(.135,.125))<0.)c=c5;
#endif
 return c;}
vec3 nrm(vec3 p){vec2 e=vec2(.0015,-.0015);return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x);}
void main(){pose();pal();vec2 u=(gl_FragCoord.xy-.5*R)/R.y;vec3 ro=vec3(u.x*V,1.17+u.y*V,4.),rd=vec3(0.,0.,-1.);
 ro.yz=(ro-vec3(0.,1.,0.)).yz*r2(-.10)+vec2(1.,0.);rd.yz*=r2(-.10);ro.xz*=r2(Y);rd.xz*=r2(Y);
 float t=1.8;vec2 m=vec2(1.);float near=9.;bool hit=false;for(int i=0;i<110;i++){vec3 p=ro+rd*t;m=map(p);near=min(near,m.x);if(m.x<.0012){hit=true;break;}t+=m.x*.72;if(t>6.6)break;}
 if(!hit){gl_FragColor=vec4(0.);return;}
 vec3 p=ro+rd*t,n=nrm(p),L=vec3(-.45,.72,.55);L.xz*=r2(Y);L=normalize(L);vec3 c=colr(p,m.y);c=pow(c,vec3(1.7));
 float df=dot(n,L)*.5+.5,ao=0.;for(int i=1;i<5;i++){float s=float(i)*.055;ao+=(s-map(p+n*s).x)/pow(1.7,float(i));}ao=clamp(1.-1.9*ao,0.,1.);
 float sh=1.;{float s=.05;for(int i=0;i<16;i++){float d=map(p+n*.02+L*s).x;sh=min(sh,9.*d/s);s+=clamp(d,.03,.14);if(sh<.01)break;}sh=clamp(sh,0.,1.);}
 float lit=smoothstep(.36,.66,df*mix(.72,1.,sh));vec3 shade=mix(vec3(.50,.43,.60),vec3(1.04,1.,.95),lit);
 float f=1.-max(dot(n,-rd),0.);vec3 o=c*shade*mix(.62,1.,ao);o+=c*pow(f,2.5)*.35*max(n.y+.3,0.);
 float sp=pow(max(dot(reflect(rd,n),L),0.),38.);o+=sp*.16;
#if CH==4
 o+=c*.18;o+=smoothstep(.25,.9,sp)*.55;
#endif
 if(m.y>8.5&&m.y<9.5)o=mix(o,c*1.15,.55);
 o=pow(o,vec3(1./1.7));o=mix(o,o*vec3(.30,.24,.32),smoothstep(.80,.93,f));float al=1.;
#if CH==26
 al=mix(.16,1.,smoothstep(.06,.62,p.y));
#endif
 gl_FragColor=vec4(clamp(o,0.,1.),al);}`;
const VS='attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
const G=document.createElement('canvas'),gl=G.getContext('webgl',{preserveDrawingBuffer:true,premultipliedAlpha:false}),PR={};
function prog(i){if(PR[i])return PR[i];const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,`#define CH ${i}\n`+FS]]){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(NAMES[i]+': '+gl.getShaderInfoLog(o));gl.attachShader(p,o)}
 gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(NAMES[i]+' link: '+gl.getProgramInfoLog(p));return PR[i]={p,u:n=>gl.getUniformLocation(p,n)}}
if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW)}
// Draw character i on a 2D canvas. ss = supersampling, for smooth edges.
function draw3d(cv,i,{pose=0,yaw=-.35,t=0,ss=2,shut=0,view=2.75}={}){const s=cv.width*ss,{p,u}=prog(i);if(G.width!=s||G.height!=s)G.width=G.height=s;gl.viewport(0,0,s,s);gl.useProgram(p);const a=gl.getAttribLocation(p,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
 gl.uniform2f(u('R'),s,s);gl.uniform1f(u('T'),t);gl.uniform1f(u('V'),view);gl.uniform1f(u('B'),shut);gl.uniform1f(u('Y'),yaw);gl.uniform1i(u('P'),pose);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.drawArrays(gl.TRIANGLES,0,3);const c=cv.getContext('2d');c.imageSmoothingQuality='high';c.clearRect(0,0,cv.width,cv.height);c.drawImage(G,0,0,cv.width,cv.height)}
