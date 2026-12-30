#version 330
uniform sampler2D p3d_Texture0;
uniform sampler2D shade;
uniform sampler2D siteShade;
uniform sampler2D randomMap;
uniform vec3 eye;
uniform vec3 plane;
uniform vec3 sun;
uniform vec3 east;
uniform vec3 north;
uniform float kind;
uniform float seconds;
uniform vec4 studioGear;
uniform vec4 studioBody;
in vec3 world;
in vec3 localPos;
in vec3 normal;
in vec3 tint;
in vec2 uv;
out vec4 frag;
float noiseAt(vec2 p){return texture(randomMap,p/512.).r;}
float fbm(vec2 p) {
    return .49*noiseAt(p)+.255*noiseAt(p*2.15)+.145*noiseAt(p*4.5)+.07*noiseAt(p*9.)+.04*noiseAt(p*17.);
}
vec3 sky(vec3 v) {
    float h=max(v.z,0.);
    float sunward=max(dot(v,sun),0.);
    vec3 horizon=mix(vec3(.86,.925,.955),vec3(1.,.861,.69),pow(sunward,5.));
    vec3 c=mix(horizon,mix(vec3(.20,.59,.86),vec3(.07,.27,.56),smoothstep(.22,1.,h)),1.-exp(-h*5.4));
    if(h>.035) {
        vec2 p = (v.xy/max(.03,h)+eye.xy/4000.)*vec2(2.7,5.3)+vec2(seconds*.014,17.);
        float a=fbm(p);
        float b=fbm(p+vec2(.07,-.09));
        vec3 cloud=mix(vec3(.68,.77,.88),vec3(1.,.995,.97),smoothstep(-.04,.045,a-b+.021));
        c=mix(c, cloud, smoothstep(.52,.694,a)*.96*smoothstep(.032,.145,h));
    }
    return c + vec3(1.,.78,.52)*(.3*pow(sunward,18.)+.65*pow(sunward,420.)+2.*smoothstep(.9998,.99996,sunward));
}
float shadow(vec3 n){
    vec3 d=world-plane;
    vec2 st=vec2(dot(d,east),dot(d,north))/52.+.5;
    if(any(greaterThan(abs(st-.5),vec2(.49))) || length(d)>80.) return 0.;
    float depth=dot(d,sun)/64.+.5;
    float bias=.003+(.003*(1.-max(0.,dot(n,sun))));
    float s=0.;
    for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
        float t=texture(shade,st+vec2(i,j)*.00096).r;
        s+=smoothstep(depth+bias,depth+bias+.004,t);
    }
    return (s/9.)*(1.-smoothstep(32.,66.,length(d)));
}
float stripe(float x, float period, float width) {
    float fw=max(fwidth(x),.0001);
    float d=abs(mod(x+period*.5,period)-period*.5);
    return (1.-smoothstep(width-fw*.5,width+fw*.5,d))*min(1.,width*2./fw)*(1.-smoothstep(.35,1.,fw/period));
}
vec3 studio(vec3 v) {
    vec3 c=mix(vec3(.055,.11,.165),vec3(.31,.415,.505),smoothstep(-.23,.38,-v.z));
    if(v.z<-.0001 && eye.z>0.) {
        vec2 p=eye.xy+v.xy*(-eye.z/v.z);
        vec2 q=p/studioBody.x;
        float s=.34*exp(-dot(q/vec2(5.,16.),q/vec2(5.,16.)))+.145*exp(-.022*q.x*q.x-.22*q.y*q.y);
        vec2 nose = p-vec2(0.,studioGear.z);
        float contacts=exp(-1.5*dot(nose,nose));
        vec2 truck = (vec2(abs(p.x),p.y)-studioGear.xy)/vec2(1.,studioBody.y);
        contacts+=exp(-1.5*dot(truck,truck));
        if(studioBody.z>0.){
            vec2 body=(vec2(abs(p.x),p.y)-studioBody.zw)/vec2(1.,1.9);
            contacts+=exp(-1.5*dot(body,body));
        }
        s+=.49*contacts*smoothstep(.72,1.,studioGear.w);
        float grid=max(stripe(p.x,5.,.011),stripe(p.y,5.,.011));
        c=c*(1.-s)+vec3(.043,.058,.07)*grid*exp(-length(p)*.025);
    }
    return c;
}
void main(){
    // 24-bit linear perspective depth loses centimetres at runway distances.
    // This only runs on the perspective pass, never on the sun's depth map.
    gl_FragDepth=log2(1.+1./gl_FragCoord.w)/log2(74001.);
    vec3 v=normalize(world-eye);
    float dist=distance(eye,world);
    if(kind==8.){frag=vec4(studio(v),1.);return;}
    if(kind==1.) {frag=vec4(sky(v),1.);return;}
    vec3 a=tint*texture(p3d_Texture0,uv).rgb;
    if(kind==10. && localPos.y>15.34){
        // Project the cheatline in aircraft space across the windshield UV islands.
        float k=smoothstep(0.,5.6,19.735-localPos.y);
        float z=localPos.z;
        float top=mix(2.835,3.076,k);
        float border=mix(2.715,2.854,k);
        float navy=mix(2.674,2.807,k);
        float low=mix(2.139,2.319,k);
        float gold=mix(2.10,2.274,k);
        float bottom=mix(1.955,2.091,k);
        float aa=max(.001,fwidth(z)*.58);
        vec3 base=vec3(.969,.976,.988);
        vec3 blue=vec3(0.,.451,.592);
        vec3 amber=vec3(.98,.675,.133);
        vec3 band=mix(base,blue,smoothstep(bottom-aa,bottom+aa,z));
        band=mix(band,amber,smoothstep(gold-aa,gold+aa,z));
        band=mix(band,vec3(.004,.078,.204),smoothstep(low-aa,low+aa,z));
        band=mix(band,amber,smoothstep(navy-aa,navy+aa,z));
        band=mix(band,blue,smoothstep(border-aa,border+aa,z));
        band=mix(band,base,smoothstep(top-aa,top+aa,z));
        // Blend to the UV artwork aft of the radome, ahead of the service door.
        float fade=smoothstep(15.34,15.8,localPos.y);
        a=mix(a,band,fade);
    }
    if(kind==6.) {frag=vec4(a,1.);return;}
    vec3 n=normalize(normal);
    if(dot(n,v)>0.)n=-n;
    if(kind==7. || kind==17.){
        vec3 r=reflect(v,n);
        float fres=pow(1.-abs(dot(n,v)),3.);
        vec3 glass=mix(vec3(.024,.06,.095),vec3(.14,.23,.285),smoothstep(-.35,1.,r.z));
        if(kind==17.){
            // Sky and a long overhead softbox reflected by the curved hood.
            float band = smoothstep(.41,.50,r.z)*(1.-smoothstep(.53,.62,r.z));
            float light = .12*band + .31*pow(max(0.,dot(r,normalize(vec3(.15,.45,1.)))),48.);
            vec3 reflection = vec3(.16,.205,.243) + sky(r)*.33 + vec3(.83,.94,1.)*light;
            frag = vec4(reflection, .30 + .53*fres + .24*light);
            return;
        }
        frag=vec4(glass+(.088+fres*.21)*sky(r)+.035*smoothstep(.28,.56,r.z),1.);
        return;
    }
    float spec=.18;
    if(kind==2. || kind==3.){
        vec2 p=world.xy;
        float m=noiseAt(p*.22)+noiseAt(p*3.)+.6*noiseAt(p*31.)-1.3;
        if(kind==2.) {
            a*=.92+.126*m+.06*noiseAt(vec2(p.x*2.,p.y*.014));
            a*=1.-.155*max(stripe(p.x,5.,.016),stripe(p.y,6.,.016));
            a*=.95+.095*noiseAt(p*vec2(1.75,.16))+.03*noiseAt(p*vec2(.033,.014));
            if(abs(p.x)<21.7 && p.y>0. && p.y<3200.) {
                float y=min(p.y,3200.-p.y);
                a*=1.-.38*smoothstep(120.,340.,y)*(1.-smoothstep(400.,1100.,y))*
                    (1.-smoothstep(1.,6.,abs(abs(p.x)-2.85)))*noiseAt(p*vec2(9.,.02));
            }
        } else {
            float mottle=fbm(p*vec2(.013,.008));
            float cut=stripe(p.x+p.y*.053,25.,6.);
            a=mix(a,vec3(.54,.525,.238),smoothstep(.43,.82,mottle)*.66);
            a*=.76+.21*m+.32*noiseAt(p*.025)+.065*cut+.08*noiseAt(p*vec2(.4,.042));
            if(p.x< -620.){
                float plot=stripe(p.x+16.+77.5,155.,51.)*stripe(p.y+79.5,159.,50.);
                a=mix(a,vec3(.436,.447,.432),plot*.79);
                float walk=max(stripe(p.x+16.,155.,12.),stripe(p.y,159.,11.));
                a=mix(a,vec3(.58,.56,.52),walk);
                float sx=stripe(p.x+16.,155.,9.);
                float sy=stripe(p.y,159.,8.);
                a=mix(a,vec3(.315,.34,.365),max(sx,sy));
                a=mix(a,vec3(.74,.68,.54),.71*max(stripe(p.x+16.,155.,.16),stripe(p.y,159.,.16)));
            }
        }
        a*=texture(siteShade,(p+vec2(2400.,2212.))/vec2(3072.,6912.)).r;
        spec=.04;
    }
    if(kind==9. && abs(n.z)<.4) {
        float x=(abs(n.x)>.5 ? world.y : world.x);
        float panes=stripe(x,4.1,1.51)*stripe(world.z+1.,3.95,1.24);
        a=mix(a,vec3(.22,.36,.456)+noiseAt(world.xy*.087)*.116,panes*.88);
    }
    vec3 h=normalize(sun-v);
    float ndl=max(dot(n,sun),0.);
    float s=shadow(n);
    vec3 light=mix(vec3(.40,.435,.50),vec3(.77,.83,.94),n.z*.5+.5);
    vec3 result=a*(light+vec3(.43,.37,.292)*ndl*(1.-s));
    result+=spec*vec3(1.,.93,.81)*pow(max(dot(n,h),0.),49.)*(1.-s);
    if(kind==0. || kind==10.) result += vec3(.059,.085,.12)*pow(1.-max(0.,dot(n,-v)),3.);
    if(kind==4.) {
        vec2 p=world.xy*.07;
        float r=fbm(p*vec2(1.,4.)+vec2(0.,seconds*.52));
        float coast=length(max(abs(world.xy-vec2(-265.,1580.))-vec2(870.,1990.),0.));
        result=mix(vec3(.022,.275,.411),vec3(.24,.57,.64),r);
        result+=vec3(.026,.135,.088)*exp(-coast*.003);
        result+=vec3(.061,.078,.084)*(fbm(p*vec2(7.,38.)+vec2(0.,seconds*.26))-.42);
        result+=pow(max(0.,dot(reflect(v,normalize(vec3(.04,r*.44-.22,1.))),sun)),270.)*vec3(1.,.8,.5);
    }
    if(kind==5.)result=1.38*a;
    if(kind==0. || kind==10.) result = result*.91 + vec3(.014,.019,.021);
    float haze=1.-exp(-dist*.00024);
    vec3 mist=mix(vec3(.74,.845,.935),vec3(1.,.83,.63),pow(max(dot(sun,v),0.),6.));
    frag=vec4(mix(result,mist,haze),1.);
}
