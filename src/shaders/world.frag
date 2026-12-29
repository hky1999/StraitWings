#version 330
uniform sampler2D p3d_Texture0;
uniform sampler2D shade;
uniform sampler2D randomMap;
uniform vec3 eye;
uniform vec3 plane;
uniform vec3 sun;
uniform vec3 east;
uniform vec3 north;
uniform float kind;
uniform float seconds;
in vec3 world;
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
void main(){
    vec3 v=normalize(world-eye);
    float dist=distance(eye,world);
    if(kind==1.) {frag=vec4(sky(v),1.);return;}
    vec3 a=tint*texture(p3d_Texture0,uv).rgb;
    if(kind==6.) {frag=vec4(a,1.);return;}
    vec3 n=normalize(normal);
    if(dot(n,v)>0.)n=-n;
    if(kind==7.){
        float ref=reflect(v,n).z;
        vec3 glass=mix(vec3(.032,.068,.101),vec3(.18,.295,.38),smoothstep(-.25,1.,ref));
        frag=vec4(glass+.055*noiseAt(world.xy*4.),1.);
        return;
    }
    float spec=.18;
    if(kind==2. || kind==3.){
        vec2 p=world.xy;
        float m=noiseAt(p*.22)+noiseAt(p*3.)+.6*noiseAt(p*31.)-1.3;
        if(kind==2.) {
            a*=.92+.126*m+.06*noiseAt(vec2(p.x*2.,p.y*.014));
            a*=1.-.09*float(fract(p.x/5.)<.004 || fract(p.y/6.)<.003);
            if(abs(p.x)<21.7 && p.y>0. && p.y<3200.) {
                float y=min(p.y,3200.-p.y);
                a*=1.-.38*smoothstep(120.,340.,y)*(1.-smoothstep(400.,1100.,y))*
                    (1.-smoothstep(1.,6.,abs(abs(p.x)-2.85)))*noiseAt(p*vec2(9.,.02));
            }
        } else {
            a*=.86+.23*m+.31*noiseAt(p*.025)+.075*step(12.,mod(p.x,24.));
        }
        spec=.04;
    }
    vec3 h=normalize(sun-v);
    float ndl=max(dot(n,sun),0.);
    float s=shadow(n);
    vec3 light=mix(vec3(.40,.435,.50),vec3(.77,.83,.94),n.z*.5+.5);
    vec3 result=a*(light+vec3(.43,.37,.292)*ndl*(1.-s));
    result+=spec*vec3(1.,.93,.81)*pow(max(dot(n,h),0.),49.)*(1.-s);
    if(kind==0.) result += vec3(.059,.085,.12)*pow(1.-max(0.,dot(n,-v)),3.);
    if(kind==4.) {
        vec2 p=world.xy*.07;
        float r=fbm(p*vec2(1.,4.)+vec2(0.,seconds*.52));
        result=mix(vec3(.015,.36,.51),vec3(.27,.67,.73),r);
        result+=pow(max(0.,dot(reflect(v,normalize(vec3(.04,r*.44-.22,1.))),sun)),270.)*vec3(1.,.8,.5);
    }
    if(kind==5.)result=1.38*a;
    if(kind==0.) result = result*.91 + vec3(.014,.019,.021);
    float haze=1.-exp(-dist*.00024);
    vec3 mist=mix(vec3(.74,.845,.935),vec3(1.,.83,.63),pow(max(dot(sun,v),0.),6.));
    frag=vec4(mix(result,mist,haze),1.);
}
