/* Extra Long Sword source geometry. A web, a detached cast and a field
 * are separate lifetimes. No surface is submitted from a guest PEL. */
static inline float ls_frac(float t){return t-floorf(t);}
static inline bool ls_sector(const LsPacket *p,unsigned k){
    k&=LS_RIM-1;
    return (p->terrain[k>>5]&(1u<<(k&31)))!=0;
}
static inline float ls_azimuth(float x,float z){
    float q=atan2f(x,z)*((float)LS_RIM/6.28318530718f);
    return q<0?q+LS_RIM:q;
}
static bool ls_floor_height(const LsPacket *p,float q,float *height){
    unsigned k=(unsigned)q;
    if(!ls_sector(p,k))return false;
    *height=re_lerp(p->ground[k&(LS_RIM-1)],p->ground[(k+1)&(LS_RIM-1)],q-k);
    return isfinite(*height)&&fabsf(*height-p->center[1])<2200;
}
/* Thin field sectors sometimes straddle a wall. Check the intermediate
 * probes as well as the end vertices before emitting the triangle. */
static bool ls_connected_arc(const LsPacket *p,float a,float b){
    if(a>b){float tmp=b;b=a;a=tmp;}
    if(b-a>.5f*LS_RIM){float tmp=b;b=a+LS_RIM;a=tmp;}
    if(b-a>12.f)return false;
    for(unsigned j=(unsigned)a;j<=(unsigned)b;j++)if(!ls_sector(p,j))return false;
    return true;
}
/* Resample each existing 1301 sheet onto the angular coordinates of the
 * terrain probes. A short run of just one valid sector is still visible.
 * The old all-or-nothing rejection of a complete 2-sector triangle would
 * lose these runs near a rock. No interpolation through invalid spokes. */
static bool ls_outer_sheet(const LsPacket *p,const LsFormGeo *g,const ReTile *t,ReVec x,ReVec y,ReVec z,
                           ReVec origin,ReVec tint,float opacity,float scroll,float scale,const float depth[4]){
    ReDraw *d=&ls_scene.draw;
    unsigned start=d->n;
    float phase=ls_azimuth(-z.x,-z.z);
    /* A run of adjacent sectors shares both projected edge vertices on
       each sheet. Recompute after gaps and invalid floor samples, never
       cross a wall or reuse a previous revolution/frame. */
    RmSceneVertexV1 edge[2][2][2];
    unsigned last=LS_RIM+1,prev=0;
    bool ready=false;
    for(unsigned k=0;k<LS_RIM;){
        if(!ls_sector(p,k)){k++;continue;}
        unsigned end=k+1;
        if(end<LS_RIM&&ls_sector(p,end)&&
           fabsf(p->ground[k]+p->ground[(end+1)&127]-2*p->ground[end])<22)end++;
        bool left=!ls_sector(p,k+LS_RIM-1),right=!ls_sector(p,end);
        unsigned segments=left||right?2:1;
        if(!ls_reserve(12*segments))break;
        bool shared=ready&&last==k&&!left;
        for(unsigned cut=shared?1:0;cut<=segments;cut++){
            float ix=k+cut*(float)(end-k)/segments;
            unsigned a0=(unsigned)ix;
            float height=re_lerp(p->ground[a0&(LS_RIM-1)],p->ground[(a0+1)&(LS_RIM-1)],ix-a0);
            float clip=(left?re_unit(2*(ix-k)):1)*(right?re_unit(2*(end-ix)):1);
            if(!isfinite(height)||fabsf(height-p->center[1])>2200){ready=false;continue;}
            float coord=ls_frac((ix-phase)/LS_RIM)*64;
            unsigned i=(unsigned)coord;
            if(i>=64){i=0;coord=0;}
            float w=coord-i;
            unsigned next=prev^1;
            for(unsigned sheet=0;sheet<2;sheet++){
                const RmSceneVertexV1 *from=edge[prev][sheet];
                RmSceneVertexV1 *to=edge[next][sheet];
                for(unsigned face=0;face<2;face++){
                    const LsPoint *v=g->p+130*sheet+2*i+face;
                    ReVec a=re_mix(v->p,v[2].p,w);
                    ReVec projected=re_mad(re_mad(re_mad(origin,x,a.x),y,a.y),z,a.z);
                    projected.y=height+fmaxf(fabsf(y.y*a.y)+3,origin.y-p->center[1]+
                        re_clip(x.y*a.x+z.y*a.z,-24.f,24.f))+y.y*a.y;
                    float alpha=clip*opacity*re_lerp(v->a,v[2].a,w)*ls_fade(depth,projected);
                    float uv=ls_frac(scroll+scale*re_lerp(v->v,v[2].v,w));
                    to[face]=re_vertex(&d->view,projected,t,v->u+.5f,uv,re_color(tint,alpha));
                }
                if(!cut||!ready)continue;
                if(ls_outside(from)&ls_outside(from+1)&ls_outside(to)&ls_outside(to+1))continue;
                re_quad(d,(RmSceneVertexV1[]){from[0],from[1],to[1],to[0]});
            }
            prev=next;
            ready=true;
        }
        last=k=end;
    }
    return d->n>start;
}

/* 0071's 2+4+4 radial surfaces meet on L_Finger_06. During the
 * initial overlap share intensity within each group and reduce the neutral
 * component while keeping peak blue. Preserve all UVs, phases and radii.
 * Once part 21 has expired, part 23 resumes its unmodified tail. */
static inline void ls_moon_launch(const LsForm *m,float age,ReVec anchor,ReVec *rgb,float *opacity){
    if(m->id!=3011||age>=LS_MOON_FAN||m->part<21||m->part>23)return;
    float onset=LS_MOON_CORE*.5f;
    float mix=re_smoothstep((LS_MOON_FAN-age)/(LS_MOON_FAN-onset));
    float white=fminf(rgb->x,fminf(rgb->y,rgb->z))*(.65f*mix);
    float peak=fmaxf(rgb->x,fmaxf(rgb->y,rgb->z));
    if(peak>white)*rgb=re_mul(re_mad(*rgb,re_vec(1,1,1),-white),peak/(peak-white));
    float share=m->cap==2?.70710678f:.5f;
    *opacity*=re_lerp(1.f,share*(1.f-.18f*ls_close(anchor)),mix);
}
static void ls_form_one(const LsPacket *p,const LsCast *e,unsigned track,float age,unsigned cycle){
    const LsForm *m=ls_forms+track;
    if(age<0)return;
    if(m->hold)age=fminf(age,(float)m->hold);
    if(age>=m->life)return;
    const bool rim=m->id==3000||m->id==3001;
    const bool web=m->id==34020;
    const bool edge=m->id==3001;
    if(rim&&(!p->field||!p->connected))return;
    unsigned frame=(unsigned)age;
    float part=age-frame;
    const LsFormKey *k=ls_form_keys+m->start+frame,*h=k+(frame+1<m->life);
    float opacity=re_lerp(k->alpha,h->alpha,part);
    if(!(opacity>.0001f))return;
    const LsFormGeo *g=ls_form_geo+m->geom;
    const LsPose *bp=e?&e->start:&ls_scene.pose;
    ReVec anchor;
    if(rim)anchor=ls_vec3(p->center);
    else if(m->socket==LS_POINT)anchor=e->point;
    else{
        if(!(bp->valid&(1u<<m->socket)))return;
        anchor=bp->origin[m->socket];
        if(m->socket==LS_LEFT){
            /* Capture each delayed emitter at birth. Freeze its final wrist
             * position on release, including when the next action starts. */
            if(ls_scene.bindings[track].birth!=e->seed){
                ls_scene.bindings[track].birth=e->seed;
                if((ls_scene.pose.valid&(1u<<LS_LEFT))&&e->action==p->action)
                    anchor=ls_scene.pose.origin[LS_LEFT];
                ls_scene.bindings[track].initial=ls_scene.bindings[track].fixed=anchor;
            }
            if((ls_scene.pose.valid&(1u<<LS_LEFT))&&age<=m->release&&e->action==p->action)
                ls_scene.bindings[track].fixed=re_mix(ls_scene.bindings[track].initial,ls_scene.pose.origin[LS_LEFT],m->inherit);
            anchor=ls_scene.bindings[track].fixed;
        }
    }
    if(!ls_finite(anchor))return;
    ReVec x=re_mix(k->x,h->x,part),y=re_mix(k->y,h->y,part),z=re_mix(k->z,h->z,part);
    ReVec shift=re_mix(k->p,h->p,part);
    if(!rim){
        x=ls_rotate(x,bp);y=ls_rotate(y,bp);z=ls_rotate(z,bp);
        shift=ls_rotate(shift,bp);
    }else if(edge){
        /* Emitter random range is sampled once per actual revolution. */
        unsigned seed=7919*p->field+1013904223u*(cycle+1);
        ReVec twist=ls_scatter(&seed,re_vec(0,0,0),ls_outer_spread);
        shift.y+=ls_signed(&seed)*ls_outer_height;
        twist.y+=(ls_outer_rate+ls_signed(&seed)*ls_outer_spin)*age;
        x=ls_turn(x,twist);y=ls_turn(y,twist);z=ls_turn(z,twist);
    }
    ReVec pos=ls_add(anchor,shift);
    ReVec tint=re_mix(k->rgb,h->rgb,part);
    float power=re_lerp(k->power,h->power,part);
    /* Web, water counter, and outer moon share the same source blue.
       Preserve the RGB ratios. Animated 3010 keys already contain their
       intensity scale, so do not multiply it into opacity a second time. */
    if(web||edge)opacity*=.9f;
    else if(rim)opacity*=.35f;
    ReVec rgb=tint;
    ls_moon_launch(m,age,anchor,&rgb,&opacity);
    if(!ls_reserve(g->n))return;
    ReDraw *d=&ls_scene.draw;
    const ReTile *tx=ls_tiles+m->tile;
    if(edge){
        if(ls_outer_sheet(p,g,tx,x,y,z,pos,rgb,opacity,k->uv[1],k->uv[3],m->depth)&&!(ls_scene.seenForm&(1u<<4))){
            ls_scene.seenForm|=1u<<4;
            char txt[140];
            snprintf(txt,sizeof txt,"LS EFX form id=3001 part=1 age=%.2f F=%.2f spokes=%u",age,p->frame,p->connected);
            host->log(host,1,txt);
        }
        return;
    }
    RmSceneVertexV1 verts[300];
    float sector[300]; unsigned char flags[300];
    for(unsigned i=0;i<g->np;i++){
        const LsPoint *w=g->p+i;
        ReVec q=re_mad(re_mad(re_mad(pos,x,w->p.x),y,w->p.y),z,w->p.z);
        if(rim){
            float sec=ls_azimuth(q.x-anchor.x,q.z-anchor.z),floor;
            if(!ls_floor_height(p,sec,&floor)){sector[i]=-1;continue;}
            q.y+=floor-anchor.y;
            sector[i]=sec;
        }
        float u,v;
        if(web){
            u=w->u+.5f;
            v=ls_frac(k->uv[1]+k->uv[3]*w->v);
        }else{
            u=ls_frac(k->uv[0]+k->uv[2]*w->u);
            v=ls_frac(k->uv[1]+k->uv[3]*w->v);
        }
        float a=w->a*opacity*ls_fade(m->depth,q);
        if(!web&&power>1)a*=powf(fmaxf(.001f,w->a),power-1);
        verts[i]=re_vertex(&d->view,q,tx,u,v,re_color(rgb,a));
        flags[i]=(unsigned char)ls_outside(verts+i);
    }
    unsigned begin=d->n;
    for(unsigned t=0;t<g->n;t+=3){
        unsigned a=g->index[t],b=g->index[t+1],c=g->index[t+2];
        if(rim&&(sector[a]<0||sector[b]<0||sector[c]<0||
           !ls_connected_arc(p,sector[a],sector[b])||!ls_connected_arc(p,sector[a],sector[c])||
           !ls_connected_arc(p,sector[b],sector[c])))continue;
        /* Invalid floor sectors have already been rejected above. */
        if(flags[a]&flags[b]&flags[c])continue;
        d->vertices[d->n++]=verts[a];
        d->vertices[d->n++]=verts[b];
        d->vertices[d->n++]=verts[c];
    }
    if(d->n>begin){
        unsigned mask=1u<<(m->id==34020?m->part:m->id==3000?5:m->part);
        if(!(ls_scene.seenForm&mask)){
            ls_scene.seenForm|=mask;
            char txt[138];
            snprintf(txt,sizeof txt,"LS EFX form id=%u part=%u age=%.2f F=%.2f submittedVerts=%u spokes=%u",
                     m->id,m->part,age,p->frame,d->n-begin,p->connected);
            host->log(host,1,txt);
        }
    }
}
static void ls_form_cast(const LsPacket *p,const LsCast *e){
    if(e->id!=34020&&e->id!=3010&&e->id!=3011&&e->id!=3012)return;
    unsigned first,end;
    if(!ls_forms_range(e->id,&first,&end))return;
    for(unsigned j=first;j<end;j++)
        ls_form_one(p,e,j,e->age-ls_forms[j].at,0);
}
static void ls_outer_mesh(const LsPacket *p){
    if(!p->field||!p->connected||p->fieldAge<0)return;
    unsigned first,end,unused;
    if(!ls_forms_range(3000,&first,&unused)||!ls_forms_range(3001,&unused,&end))return;
    for(unsigned j=first;j<end;j++){
        const LsForm *m=ls_forms+j;
        if((m->id!=3001&&m->id!=3000)||p->fieldAge<m->at)continue;
        float elapsed=p->fieldAge-m->at;
        unsigned cycle=m->cycle?(unsigned)(elapsed/m->cycle):0;
        for(unsigned k=0;k<m->cap&&k<=cycle;k++){
            unsigned born=cycle-k;
            ls_form_one(p,NULL,j,elapsed-m->cycle*born,born);
        }
    }
}

static void ls_trail(const ReVec *points,const float *distance,unsigned n,float reach,float alpha,
                     float width,float w0,float w1,ReVec start,ReVec end,float a0,float a1,
                     float threshold,const ReTile *t,const float depth[4]){
    if(n<2||reach<.01f||!ls_reserve(6*(n-1)))return;
    ReDraw *d=&ls_scene.draw;
    RmSceneVertexV1 q[4];
    unsigned ready=0;
    for(unsigned j=0;j<n;j++){
        ReVec along=re_mad(points[j+1<n?j+1:j],points[j?j-1:0],-1);
        ReVec across=re_cross(along,d->view.z);
        if(!re_normalize(&across)){ready=0;continue;}
        float frac=re_unit(distance[j]/reach);
        float r=re_unit(frac/threshold);
        float size=.5f*width*re_lerp(w0,w1,r);
        uint32_t tint=re_color(re_mix(start,end,r),alpha*re_lerp(a0,a1,r)*re_unit((1-frac)/(1-threshold))*ls_fade(depth,points[j]));
        if(ready){q[0]=q[3];q[1]=q[2];}
        q[3]=re_vertex(&d->view,re_mad(points[j],across,-size),t,0,frac,tint);
        q[2]=re_vertex(&d->view,re_mad(points[j],across,size),t,1,frac,tint);
        if(ready)re_quad(d,q);
        ready=1;
    }
}
static ReVec ls_silk_position(const LsPose *b,float age){
    unsigned a=(unsigned)age;
    return ls_at(b,LS_COG,b->origin[LS_COG],
        re_mix(ls_tempered_path[a],ls_tempered_path[a+(a+1<LS_LEN(ls_tempered_path))],age-a));
}
static void ls_tempered(const LsPacket *p){
    float age=p->flight-LS_TEMPERED_DELAY;
    if(!(age>0&&age<LS_LEN(ls_tempered_path)))return;
    const LsLayer *l=ls_layer(34600,LFX_FOLLOW);
    if(!l)return;
    const float *k=ls_tempered_style;
    ReVec pts[LS_LEN(ls_tempered_path)+1];
    float path[LS_LEN(pts)]={0};
    pts[0]=ls_silk_position(&ls_scene.pose,age);
    unsigned n=1;
    for(float a=age;a>0&&n<LS_LEN(pts);){
        a=fmaxf(0,a-1);
        ReVec pos=ls_silk_position(&ls_scene.pose,a);
        float len=sqrtf(ls_sq_dist(pts[n-1],pos));
        if(len<.001f)continue;
        float segment=fminf(len,k[8]-path[n-1]);
        pts[n]=re_mix(pts[n-1],pos,segment/len);
        path[n]=path[n-1]+segment;
        if(path[n++]>=k[8])break;
    }
    float strength=fminf(re_unit((age+1)/LS_TEMPERED_RISE),re_unit((LS_LEN(ls_tempered_path)-age)/LS_TEMPERED_FADE));
    ls_trail(pts,path,n,k[8],k[23]*strength,k[5],k[0],k[15],ls_vec3(k+1),re_vec(k[6],k[7],k[10]),k[4],k[11],
             k[9],ls_tex(l,0,age),l->depth);
}
static void ls_outer_trail(const LsPacket *p){
    if(!p->field||!p->connected||p->fieldAge<=LS_OUTER_TRAIL)return;
    const LsLayer *l=ls_layer(3001,LFX_FOLLOW);
    if(!l)return;
    const float *s=ls_outer_style;
    ReVec pts[9];
    float path[9];
    unsigned n=0;
    float elapsed=p->fieldAge-LS_OUTER_TRAIL;
    for(unsigned j=0;j<LS_LEN(pts);j++){
        float dist=(float)j*s[6]/(LS_LEN(pts)-1);
        float ang=elapsed*s[1]-dist/s[0];
        float dx=cosf(ang)*s[0],dz=-sinf(ang)*s[0],height;
        if(!ls_floor_height(p,ls_azimuth(dx,dz),&height))break;
        path[n]=dist;
        pts[n++]=re_vec(p->center[0]+dx,height+s[2],p->center[2]+dz);
    }
    ReVec tint=re_rgb(l->color);
    unsigned a=ls_outer_colors[0],b=ls_outer_colors[1];
    ls_trail(pts,path,n,s[6],s[7]*re_unit(elapsed/l->rise[0]),s[3],s[4],s[5],
        ls_times(tint,re_rgb(a)),ls_times(tint,re_rgb(b)),ls_alpha(a),ls_alpha(b),s[8],ls_tex(l,0,elapsed),l->depth);
}
