/* Deterministic per-emission variation. Rendering the same tick twice
 * cannot advance the particle sequence or draw a second set of sparks. */
static inline float ls_random(unsigned *state){
    *state=1664525u * (*state)+1013904223u;
    return (float)(*state>>8)*(1.f/16777216.f);
}
static inline float ls_signed(unsigned *s){return ls_random(s)*2.f-1.f;}
static inline ReVec ls_scatter(unsigned *s,ReVec base,ReVec spread){
    float a=ls_signed(s),b=ls_signed(s),c=ls_signed(s);
    return ls_add(base,ls_times(spread,re_vec(a,b,c)));
}
static inline float ls_range(unsigned *seed,const unsigned pair[2]){
    return re_lerp((float)pair[0],(float)pair[1],ls_random(seed));
}
static inline float ls_series(float delta,float coef,float age){
    if(!delta||age<=0.f)return 0.f;
    if(fabsf(coef-1.f)<.00001f)return age*delta;
    return delta*(1.f-powf(fmaxf(0,coef),age))/(1.f-coef);
}
static ReVec ls_turn(ReVec p,ReVec rot){
    /* RE RotationOrder=2: Z, X, Y. */
    if(rot.z){
        float cs=cosf(rot.z),sn=sinf(rot.z);
        p=re_vec(p.x*cs-p.y*sn,p.y*cs+p.x*sn,p.z);
    }
    if(rot.x){
        float cs=cosf(rot.x),sn=sinf(rot.x);
        p=re_vec(p.x,p.y*cs-p.z*sn,p.z*cs+p.y*sn);
    }
    if(rot.y){
        float cs=cosf(rot.y),sn=sinf(rot.y);
        p=re_vec(p.x*cs+p.z*sn,p.y,p.z*cs-p.x*sn);
    }
    return p;
}
static inline float ls_alpha(unsigned color){return (color>>24)/255.f;}
static const ReTile *ls_tex(const LsLayer *l,unsigned seed,float age){
    unsigned at=(l->flags&16u)?seed%l->frames:0;
    unsigned step=(unsigned)fmaxf(0,age*l->rate);
    return ls_tiles+ls_frames[l->tx+(at+step)%l->frames];
}
static const LsLayer *ls_layer(unsigned id,unsigned kind){
    for(unsigned j=0;j<LS_LEN(ls_layers);j++)
        if(ls_layers[j].id==id&&ls_layers[j].kind==kind)return ls_layers+j;
    return NULL;
}
typedef struct {
    ReVec base,vel,axis,turn,dir;
    float r,dr;
} LsPath;
static LsPath ls_path(const LsLayer *l,unsigned *seed){
    LsPath path={0};
    ReVec extent=ls_scatter(seed,l->box,l->range);
    if(l->shape==2){
        float theta=l->angle[0]+l->angle[1]*ls_random(seed);
        float radius=re_lerp(l->box.x,l->range.x,ls_random(seed));
        extent=ls_turn(re_vec(radius*cosf(theta),re_lerp(l->box.y,l->range.y,ls_random(seed)),
                                      radius*sinf(theta)),l->shapeRot);
    }else if(l->shape==1){
        extent=ls_times(extent,ls_scatter(seed,re_vec(0,0,0),re_vec(1,1,1)));
    }
    path.base=re_mul(ls_add(l->pos,extent),100.f);
    path.dir=ls_scatter(seed,l->velocity,l->cone);
    if(!re_normalize(&path.dir)){
        path.dir=extent;
        if(!re_normalize(&path.dir))path.dir=re_vec(0,1,0);
    }
    path.vel=re_mul(path.dir,l->speed[0]+l->speed[1]*ls_signed(seed));
    if(l->radial){
        path.axis=ls_scatter(seed,l->angles,l->variance);
        path.turn=ls_scatter(seed,l->turn,l->turnVar);
        path.r=100*(l->radius[0]+l->radius[1]*ls_signed(seed));
        path.dr=l->radiusStep[0]+l->radiusStep[1]*ls_signed(seed);
    }
    return path;
}
static ReVec ls_trajectory(const LsLayer *l,const LsPath *path,float age){
    ReVec local=re_mad(path->base,path->vel,ls_series(1,l->drag,age));
    if(l->id==50013)local=re_mix(local,re_vec(0,20,0),re_unit(age/80.f));
    if(l->radial){
        float radius=path->r+ls_series(path->dr,l->radial,age);
        ReVec axis=re_mad(path->axis,path->turn,ls_series(1,l->spinCoef,age));
        local=ls_add(local,ls_turn(re_vec(radius,0,0),axis));
    }
    local.y-=.5f*l->gravity*age*(age-1.f);
    /* The click scales the draw plane. Sparks which have already
       detached keep their declared world-volume spread. */
    float s=(l->id==10201||l->id==2021)&&l->n>1?1.f:l->localScale;
    return re_mad(re_mul(l->offset,100),local,s);
}
static void ls_node(const LsLayer *l,const LsCast *e,const LsPose *pose,const ReTile *tex,
                    float age,float u,float size,float alpha,unsigned seed){
    float q=re_clip(u*3,0,2.999f);
    unsigned k=(unsigned)q;
    float blend=q-k;
    ReVec ctr=re_mix(l->cloud[k],l->cloud[k+1],blend);
    ReVec span=re_mix(l->cloud[4+k],l->cloud[5+k],blend);
    ReVec dir=ls_scatter(&seed,re_vec(0,0,0),re_vec(1,1,1));
    if(!re_normalize(&dir))return;
    ReVec local=re_mad(re_mul(ctr,100.f),ls_times(dir,span),
                       fminf(55,age*(l->speed[0]+ls_signed(&seed)*l->speed[1])));
    ReVec at=ls_at(pose,l->socket,e->point,local);
    unsigned c0=l->stops[k],c1=l->stops[k+1];
    ReVec rgb=re_mix(re_rgb(c0),re_rgb(c1),blend);
    float a=re_lerp(ls_alpha(c0),ls_alpha(c1),blend)*alpha*ls_fade(l->depth,at);
    if(l->streak>0)
        re_spark(&ls_scene.draw,tex,at,ls_rotate(dir,pose),size,100*l->streak,rgb,a,false);
    else re_sprite(&ls_scene.draw,at,size,size,0,tex,re_color(rgb,a));
}
/* There is no original waveform shader in the scene API. Use the two
   authored frequency bands as periodic gates at 60 samples/s. Keep one
   deterministic phase per particle and do not advance its motion RNG. */
static float ls_pulse(const LsLayer *l,float age,unsigned seed){
    const float *b=l->blink;
    if(!(b[2]>0.f))return 1.f;
    float high=b[2]+b[4]*ls_signed(&seed);
    float low=b[5]+b[6]*ls_signed(&seed);
    float h=age*high/60.f,s=age*low/60.f;
    bool open=h-floorf(h)<b[3];
    if(b[7]>0.f&&b[7]<1.f)open=open&&s-floorf(s)<b[7];
    return open?b[1]:b[0];
}
/* Screen-space support includes the two original axes. Large fog cards get
 * a bounded footprint. Narrow sparks, silk, weapon mesh, hit points and
 * actual positions never inherit a generic distance or timing change. */
static inline void ls_card(const LsLayer *l,ReVec at,float w,float h,float roll,
                            const ReTile *tex,ReVec rgb,float a){
    const ReView *v=&ls_scene.draw.view;
    ReVec ray=re_mad(at,v->eye,-1);
    float z=re_dot(ray,v->z);
    if(!(z>v->near_z&&z<v->far_z&&w>0&&h>0&&a>0))return;
    float diameter=2*z/v->sy;
    unsigned id=l->id;
    bool flash=id>=2010&&id<=2012;
    bool rank=id>=2000&&id<=2002;
    bool click=id==10201||id==2021;
    bool contact=id==40001;
    bool secondary=(flash||rank||id==550||id==100||id==3010||id==3011||id==34030||contact);
    float broad=fminf(w,h);
    if(id==9000&&l->socket==LS_BLADE&&l->part==0){
        /* 9000/9001 share the same socket. Keep 04_0001 at contact
         * scale (20 cm -> 10 cm), never a two-metre screen-facing disc. */
        float scale=fminf(.10f,diameter*.045f/broad);
        w*=scale;h*=scale;
    }else if(id==50023&&l->part==3){
        /* The speckles follow the wire tip, inside the 20 cm half-box
         * of its 50022 companion. Preserve growth, fall and fade. */
        float scale=fminf(.16f,fminf(40.f,diameter*.065f)/broad);
        w*=scale;h*=scale;
    }else if(secondary&&broad>24.f){
        float cap=flash?.33f:rank?.27f:contact?.29f:id==100?.23f:.415f;
        float scale=fminf(1.f,diameter*cap/broad);
        w*=scale;h*=scale;
        /* Bound both on-screen area and accumulated energy, without moving
         * the beginning or the end of a flash. Crossed hits retain a core. */
        a*=re_lerp(.68f,1.f,scale);
        if(flash)a*=l->frames>1?.42f:.48f;
        else if(rank)a*=.71f;
        else if(contact&&l->part==3)a*=.67f;
        else if(id==100)a*=.77f;
        else if(id==550)a*=.56f;
        else if(id==3010||id==3011)a*=.72f;
    }else if(click&&l->n==1&&broad>24.f){
        float scale=fminf(1.f,diameter*.205f/broad);
        w*=scale;h*=scale;a*=.62f;
    }else if(id==10100||id==25011){
        h*=.8f;a*=.82f;
    }else if(id==310||id==300){
        float scale=fminf(1.f,diameter*.27f/broad);
        w*=scale;h*=scale;a*=.83f;
    }
    /* Conservative billboard bound. Include both axes at every roll. */
    float rad=.5f*(w+h);
    if(secondary&&broad>24.f&&(fabsf(re_dot(ray,v->x))>z/v->sx+rad||fabsf(re_dot(ray,v->y))>z/v->sy+rad))return;
    re_sprite(&ls_scene.draw,at,w,h,roll,tex,re_color(rgb,a));
}
static void ls_particle(const LsCast *e,const LsLayer *l,unsigned seed,float age,unsigned birth){
    float rise=ls_range(&seed,l->rise),hold=ls_range(&seed,l->stay),fall=ls_range(&seed,l->fade);
    float life=rise+hold+fall;
    if(age<0||age>=life)return;
    const LsPose *pose=l->local?&ls_scene.pose:ls_pin_at(e,birth);
    if(l->local&&(l->id==550||l->id==14000||l->id==100))pose=&e->locked;
    if(l->id==40001)pose=&e->start; /* fixed hit, including its launch yaw */
    LsPose released;
    if(l->id==100&&l->bind&&age>l->bind){
        /* Two COG releases at 15/30 and two wrist releases at 20/35.
           Each particle eases out relative to its own birth pose. */
        released=*ls_pin_at(e,birth+l->bind);
        float follow=l->release?re_unit(1.f-(age-l->bind)/l->release):0;
        if(pose->valid&(1u<<l->socket))
            released.origin[l->socket]=re_mix(released.origin[l->socket],pose->origin[l->socket],follow);
        pose=&released;
    }
    if(!(pose->valid&(1u<<l->socket)))return;
    if(ls_scene.particles>=LS_MAX_PARTICLES||!ls_reserve(l->kind==LFX_FOLLOW?30:l->kind==LFX_LINE?12:6)){
        ls_scene.drops++;return;
    }
    ls_scene.particles++;
    float scale[3];
    for(int j=0;j<3;j++)scale[j]=fmaxf(0,l->size[j]+l->spread[j]*ls_signed(&seed)+
                               ls_series(l->add[j],l->coef[j],age-l->growAt));
    float fade=fminf(re_unit((age+1)/fmaxf(1,rise)),re_unit((life-age)/fmaxf(1,fall)));
    const ReTile *tex=ls_tex(l,seed,age);
    if(l->kind==LFX_CLOUD){
        ls_node(l,e,pose,tex,age,age/life,scale[0]*100,fade*(l->id==40001?.73f:.92f),seed);
        return;
    }
    float tone=ls_random(&seed);
    /* Keep neutral range defaults from turning low-valued RGB white.
       Preserve the explicit alpha of e.g. the 3010 launch and 550 haze.
       Non-neutral ranges (including 10100 and 25011) are still sampled. */
    bool drawGlow=l->id==9000&&l->kind==LFX_LINE&&l->socket==LS_BLADE&&l->part==1;
    if(l->other==0xffffffffu&&(l->kind==LFX_CARD||drawGlow))tone=0;
    /* Coloured release shroud and a neutral range share one centre.
     * Preserve its assigned stage hue under additive blending. */
    if(l->id>=2010&&l->id<=2012&&l->frames>1)tone*=.32f;
    ReVec rgb=re_mix(re_rgb(l->color),re_rgb(l->other),tone);
    float alpha=fade*re_lerp(ls_alpha(l->color),ls_alpha(l->other),tone);
    alpha*=re_clip(.18f+.085f*sqrtf(l->power),.22f,.98f);
    alpha*=l->brightness*ls_pulse(l,age,seed);
    if(l->mask)alpha*=.32f;
    if(l->id==3010||l->id==3011)alpha*=l->id==3010?.46f:.36f;
    if(l->id==40001)alpha*=.57f;
    if(l->id==9000)alpha*=l->kind==LFX_GPU?.48f:.75f;
    if(!(alpha>=.5f/255.f))return;
    LsPath path=ls_path(l,&seed);
    ReVec local=ls_trajectory(l,&path,age);
    ReVec at=ls_at(pose,l->socket,e->point,local);
    if(l->kind==LFX_FOLLOW){
        /* Clip the backwards velocity path at the authored stretch
           length, then sample the original velocity/drag curve. */
        float stretch=100.f*scale[1],lo=0.f,hi=age;
        ReVec first=ls_trajectory(l,&path,0);
        if(ls_sq_dist(local,first)>stretch*stretch){
            for(unsigned j=0;j<7;j++){
                float t=(lo+hi)*.5f;
                if(ls_sq_dist(local,ls_trajectory(l,&path,t))>stretch*stretch)lo=t;
                else hi=t;
            }
        }
        ReVec points[6];float a[6];
        for(unsigned j=0;j<6;j++){
            float t=j/5.f;
            ReVec pos=ls_trajectory(l,&path,re_lerp(lo,age,t));
            points[j]=ls_at(pose,l->socket,e->point,pos);
            a[j]=alpha*t*ls_fade(l->depth,points[j]);
        }
        re_tape(&ls_scene.draw,points,a,6,100.f*scale[0]*scale[2],rgb,tex,0,1);
        return;
    }
    if(l->kind==LFX_LINE){
        /* EPV 9000/9001, five TypeRibbonLength emitters. The local +Z
           points along the blade. Texture repeats share the centre, and
           the width and length have distinct authored scale channels. */
        const ReView *view=&ls_scene.draw.view;
        ReVec axis=pose->axis[0][2],eye=re_mad(at,view->eye,-1);
        float fadeLine=alpha*l->line[0];
        if(l->line[2]>0&&re_normalize(&eye)){
            float angle=acosf(re_unit(fabsf(re_dot(eye,axis))));
            fadeLine*=re_unit(angle/l->line[2]);
        }
        if(!(fadeLine>0))return;
        float span=100.f*scale[0]*(l->size[1]+ls_series(l->add[2],l->coef[2],age-l->growAt));
        float width=100.f*scale[0]*l->size[2];
        if(drawGlow){
            /* The second soft spot is centred 30 cm along +Z. */
            span=fminf(.35f*span,60.f);
            width=fminf(.10f*width,10.f);
        }else if(l->id==9000&&l->socket==LS_BLADE){
            /* 04_0062 also has soft coverage on BOTH axes. Stretch it
             * along the steel, not across it. Part 8 repeats twice per
             * ribbon with up to two overlapping bursts of three. */
            width=fminf(.10f*width,7.f);
            if(l->part==8)span=fminf(span,100.f);
        }
        ReVec points[3]={re_mad(at,axis,-.5f*span),at,re_mad(at,axis,.5f*span)};
        float f[3];
        for(unsigned j=0;j<3;j++)f[j]=fadeLine*ls_fade(l->depth,points[j]);
        if(l->line[1]==1)re_tape(&ls_scene.draw,points,f,3,width,rgb,tex,0,1);
        else for(unsigned j=0;j<2;j++)re_tape(&ls_scene.draw,points+j,f,2,width,rgb,tex,0,1);
        return;
    }
    alpha*=ls_fade(l->depth,at);
    if(!(alpha>0.f))return;
    if(l->kind==LFX_THREAD){
        ReVec dir=ls_rotate(path.dir,pose);
        re_spark(&ls_scene.draw,tex,at,dir,6.f*scale[0],100.f*scale[0]*scale[1],rgb,alpha,false);
        return;
    }
    if(l->kind==LFX_GPU){
        float size=100.f*scale[0]*l->localScale;
        if(l->id==550||l->id==14000||l->id==3012){
            ReVec prev=ls_at(pose,l->socket,e->point,ls_trajectory(l,&path,age-.5f));
            ReVec dir=re_mad(at,prev,-1);
            if(re_normalize(&dir))re_spark(&ls_scene.draw,tex,at,dir,size,size*2.5f,rgb,alpha,false);
            else re_sprite(&ls_scene.draw,at,size,size,0,tex,re_color(rgb,alpha));
        }else re_sprite(&ls_scene.draw,at,size,size,l->roll+ls_signed(&seed)*l->rollrange,tex,re_color(rgb,alpha));
        return;
    }
    float w=100*scale[0]*scale[1]*l->localScale,h=100*scale[0]*scale[2]*l->localScale;
    if(l->id==10100||l->id==25011){
        /* Keep a source cutout's axis and zero crossing. Cap its angular
         * footprint in GU's closer camera, avoiding a full-screen flash. */
        float extent=l->size[2]+ls_series(l->add[2],l->coef[2],age-l->growAt);
        float limit=l->id==10100?620.f:412.f;
        w=fminf(w,limit);
        h=fminf(100*scale[0]*fabsf(extent),limit/l->size[1]*3.0f);
        alpha*=l->id==10100?.86f:.58f;
    }else if(l->id==10201||l->id==2021||l->id==10200||l->id==2020){
        if(l->n==1){
            bool gather=l->id==10200||l->id==2020;
            bool streak=h<.25f*w;
            w=fminf(w,gather?72:streak?248:154);
            h=fminf(h,gather?72:streak?38:154);
            alpha*=gather?.49f:streak?.68f:.48f;
        }
    }else if(l->id==3010||l->id==3011){w=fminf(w,275);h=fminf(h,275);}
    float roll=l->roll+ls_signed(&seed)*l->rollrange+age*l->spin;
    ls_card(l,at,w,h,roll,tex,rgb,alpha);
}
static unsigned ls_sample_count(const LsLayer *l){
    if(l->id==50022)return 3;
    if(l->id==9000&&l->kind==LFX_GPU)return 1;
    if(l->id==34020)return 4;
    if(l->id==40001&&l->kind==LFX_CLOUD)return 6;
    if(l->kind==LFX_CLOUD)return 10;
    if(l->id==3005&&l->n>10)return 10;
    if(l->id==14000&&l->kind==LFX_GPU)return 10;
    if(l->id==3012)return 4;
    return l->n;
}
static void ls_details(const LsCast *e,bool fine){
    unsigned id=e->id==9001?9000:e->id;
    unsigned first,end;
    if(!ls_layers_range(id,&first,&end))return;
    for(unsigned j=first;j<end;j++){
        const LsLayer *l=ls_layers+j;
        if(e->age<l->delay||l->kind==LFX_SPECULAR)continue;
        if((l->kind==LFX_GPU||l->kind==LFX_CLOUD||l->n>1)!=fine)continue;
        float time=e->age-l->delay;
        if(l->id==10200)time=fmodf(time,1.f);
        unsigned n=ls_sample_count(l);
        if(!n||!l->cap)continue;
        unsigned gap=l->interval?l->interval:1;
        unsigned cycle=(unsigned)time/gap;
        unsigned last=l->loops&&cycle>=l->loops?l->loops-1:cycle;
        unsigned depth=l->cap/n+(l->cap%n!=0);
        unsigned first=last+1>depth?last+1-depth:0;
        for(unsigned k=first;k<=last;k++){
            float age=time-k*gap;
            if(age>l->rise[1]+l->stay[1]+l->fade[1])continue;
            for(unsigned i=0;i<n;i++){
                unsigned seed=7919u*e->seed+1013904223u*(j+1)+45613u*(k*64+i);
                ls_particle(e,l,seed,age,l->delay+k*gap);
            }
        }
    }
}
