/* The rank-controlled Gla channel is a masked emission on the actual
 * blade. It uses neither the angle-dependent RimEmissive response nor the
 * separate GU rank mesh. The shared reader supplies only skinned triangles. */
enum { LS_SECTIONS=64 };
static void ls_extent(float *lo,float *hi,unsigned i,float x){
    lo[i]=fminf(lo[i],x);
    hi[i]=fmaxf(hi[i],x);
}
static unsigned ls_gla_map(ReWeaponRim *s,const ReView *view,const LsPose *pose,
                           const ReTile *tile,float *extent){
    const ReVec base=re_mad(pose->origin[LS_BLADE],view->eye,-1);
    const ReVec *axis=pose->axis[0];
    float longest=0,lo[LS_SECTIONS+1],hi[LS_SECTIONS+1];
    for(unsigned j=0;j<=LS_SECTIONS;j++){lo[j]=1.e5f;hi[j]=-1.e5f;}
    for(unsigned k=0;k<s->n;k++){
        RmSceneVertexV1 *v=s->v+k;
        if(s->null_normal[k])continue;
        ReVec d=re_mad(re_mad(re_mul(view->x,v->clip[0]/view->sx),view->y,v->clip[1]/view->sy),
                       view->z,v->clip[3]);
        d=re_mad(d,base,-1);
        float z=re_dot(d,axis[2]),x=re_dot(d,axis[0]);
        if(!(fabsf(x)<1000&&fabsf(z)<1000))return 0;
        v->uv[0]=x;
        v->uv[1]=z;
        longest=fmaxf(longest,z);
    }
    if(!(longest>1))return 0;
    *extent=longest;
    for(unsigned k=0;k<s->n;k++){
        if(s->null_normal[k])continue;
        float *a=s->v[k].uv;
        a[1]=re_unit(a[1]/longest)*LS_SECTIONS;
        ls_extent(lo,hi,(unsigned)(a[1]+.5f),a[0]);
    }
    /* Interpolate between vertex rows even on low-polygon weapons. A
       profile that uses the widest part of the hilt would miss the edge. */
    for(unsigned k=0;k<s->i;k+=3){
        for(unsigned j=0;j<3;j++){
            float *a=s->v[s->tri[k+j]].uv,*b=s->v[s->tri[k+(j+1)%3]].uv;
            if(a[1]>b[1]){float *tmp=b;b=a;a=tmp;}
            if(b[1]-a[1]<.001f)continue;
            for(unsigned z=(unsigned)ceilf(a[1]);z<=b[1]&&z<=LS_SECTIONS;z++)
                ls_extent(lo,hi,z,re_lerp(a[0],b[0],(z-a[1])/(b[1]-a[1])));
        }
    }
    for(unsigned k=0;k<s->n;k++){
        if(s->null_normal[k])continue;
        RmSceneVertexV1 *v=s->v+k;
        unsigned z=(unsigned)(v->uv[1]+.5f);
        float u=hi[z]-lo[z]>.001f?re_unit((v->uv[0]-lo[z])/(hi[z]-lo[z])):.5f;
        v->uv[0]=tile->u+u*tile->w;
        v->uv[1]=tile->v+v->uv[1]*(tile->h/LS_SECTIONS);
        v->clip[2]-=1.e-6f*v->clip[3];
    }
    return 1;
}
typedef struct { unsigned n;float length; } LsMasked;
static LsMasked ls_gla_prepare(const LsPacket *p,unsigned budget,bool shared){
    LsMasked none={0,0};
    if(!(ls_scene.pose.valid&(1u<<LS_BLADE))||budget<3||!p->blade||p->blade>=LS_LEN(ls_gla_levels))return none;
    uint32_t model=re_rim_word(host,p->owner,0x23a0);
    if(!model||model>UINT32_MAX-0x500||re_rim_word(host,model,0x30)!=p->owner)return none;
    const LsGlaRank *rank=ls_gla_levels+p->blade;
    const ReView *view=&ls_scene.draw.view;
    ReWeaponRim *s=&ls_equipped_rim;
    bool ok=shared;
    if(!shared){
        s->i=s->n=0;
        int capability=s->capability;
        s->capability=0; /* identify fully back-facing geometry on all hosts */
        ok=re_rim_geometry(s,host,view,model,0,1.f,0.f);
        s->capability=capability;
    }
    float length=0;
    const ReTile *tile=ls_tiles+LS_GLA_TILE;
    if(!ok||!ls_gla_map(s,view,&ls_scene.pose,tile,&length))return none;
    unsigned n=0;
    uint32_t rgba=re_color(rank->rgb,rank->alpha);
    for(unsigned j=0;j<s->i;j+=3){
        const uint16_t *ix=s->tri+j;
        if(s->back[ix[0]]&&s->back[ix[1]]&&s->back[ix[2]])continue;
        if(s->v[ix[0]].uv[1]<=tile->v&&s->v[ix[1]].uv[1]<=tile->v&&s->v[ix[2]].uv[1]<=tile->v)continue;
        if(n+3>budget)return none;
        for(unsigned k=0;k<3;k++){
            s->plain[n]=s->v[ix[k]];
            s->plain[n++].rgba=rgba;
        }
    }
    return (LsMasked){n,length};
}
static int ls_gla_post(const LsPacket *p,LsMasked prepared,unsigned budget){
    unsigned n=prepared.n;
    if(!n||n>budget)return 0;
    float length=prepared.length;
    ReWeaponRim *s=&ls_equipped_rim;
    const LsGlaRank *rank=ls_gla_levels+p->blade;
    RmSceneBatchV1 batch={sizeof batch,RM_SCENE_VERSION_V1,RM_SCENE_TEXTURED_V1|RM_SCENE_ADDITIVE_V1,n,s->plain};
    if(ls_scene.submit(host,&batch))return -1;
    if(!(ls_scene.glaLevels&(1u<<p->blade))){
        char msg[120];
        snprintf(msg,sizeof msg,"LS Gla rank=%u SEM length=%.1f intensity=%.2f vertices=%u",
                 p->blade,length,rank->alpha,n);
        host->log(host,1,msg);
        ls_scene.glaLevels|=1u<<p->blade;
    }
    return (int)n;
}

static int ls_gla_draw(const LsPacket *p,unsigned budget){
    return ls_gla_post(p,ls_gla_prepare(p,budget,false),budget);
}
