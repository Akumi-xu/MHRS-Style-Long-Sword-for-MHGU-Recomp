/* A material event has no EFX polygon. Evaluate the channels on the
 * equipped surface after the original EFX geometry has claimed its budget.
 * The part mask comes from snow.MeshMaterialEffectEvent.EffectEventPlParts. */
#include "ls_weapon_rim.h"
static ReWeaponRim ls_equipped_rim;
static const LsRimTrack *ls_rim_for(unsigned id){
    for(unsigned j=0;j<LS_LEN(ls_rim_tracks);j++)
        if(ls_rim_tracks[j].id==id)return ls_rim_tracks+j;
    return NULL;
}
static bool ls_rim_at(const LsRimTrack *t,float age,LsRimKey *v){
    if(!t||!(age>=0.f)||!isfinite(age))return false;
    const LsRimKey *a=ls_rim_keys+t->start;
    float end=a[t->count-1].t;
    if(!t->loop&&(age>=end||age>=t->appear+t->keep+t->vanish))return false;
    float f=t->loop?fmodf(age,end):age;
    while(a+2<ls_rim_keys+t->start+t->count&&f>a[1].t)a++;
    float u=re_unit((f-a[0].t)/(a[1].t-a[0].t));
    v->t=f;
    v->rgb=re_mad(a[0].rgb,re_mad(a[1].rgb,a[0].rgb,-1.f),u);
    v->w=re_lerp(a[0].w,a[1].w,u);
    v->blur=re_lerp(a[0].blur,a[1].blur,u);
    v->intensity=re_lerp(a[0].intensity,a[1].intensity,u);
    v->blend=re_lerp(a[0].blend,a[1].blend,u);
    /* CLIP uses bytes for RGB but a separate unit W. Modulate radiance
       before its one SDR compression in re_rim_submit on either host. */
    v->blend*=re_unit(v->w);
    if(t->appear&&age<t->appear)v->blend*=age/t->appear;
    if(!t->loop&&t->vanish&&age>=t->appear+t->keep)
        v->blend*=re_unit((t->appear+t->keep+t->vanish-age)/t->vanish);
    return v->blend>0&&v->intensity>0&&v->blur>0;
}
#include "scene_gla.inc"
static unsigned ls_materials(const LsPacket *p,unsigned used){
    if(!host->guest_read_u32||!host->guest_read_bytes||!p->owner||
       p->owner>UINT32_MAX-0x23a4||used>=RM_SCENE_MAX_VERTICES_V1)return 0;
    unsigned total=0;
    LsMasked held={0,0};
    bool reuse=false;
    for(unsigned part=0;part<3;part++){
        unsigned mask=part==2?2u:128u<<part;
        LsRimKey key={0};
        const LsCast *carrier=NULL;
        for(unsigned j=0;j<LS_POOL;j++){
            const LsCast *e=ls_scene.pool+j;
            if(!e->id||(carrier&&carrier->seed>=e->seed))continue;
            const LsRimTrack *t=ls_rim_for(e->id);
            LsRimKey k;
            if(t&&(mask&t->parts)&&ls_rim_at(t,e->age,&k)){key=k;carrier=e;}
        }
        if(!carrier)continue;
        uint32_t model=re_rim_word(host,p->owner,part==2?0x2388:0x23a0+4*part);
        unsigned budget=RM_SCENE_MAX_VERTICES_V1-used-total;
        if(budget<3)break;
        ls_equipped_rim.need_backface=!part&&p->blade;
        int n=(part==2?re_arm_rim:re_weapon_rim)(&ls_equipped_rim,host,ls_scene.submit,&ls_scene.draw.view,p->owner,model,
                            key.rgb,key.blur,key.intensity,key.blend,budget);
        ls_equipped_rim.need_backface=false;
        if(n>0)total+=(unsigned)n;
        /* A successful indexed rim is copied synchronously. Its clip space
         * vertices are still here. The next indexed surfaces never touch
         * s->plain, and a refused rim aborts before the deferred submission.
         * Keep the original blade > sheath > gauntlet > SEM budget order. */
        if(!part&&n>0&&ls_equipped_rim.capability==1&&p->blade){
            held=ls_gla_prepare(p,budget-(unsigned)n,true);
            reuse=true;
        }
        if(n<0)ls_scene.rimFailed++;
        if(carrier->seed!=ls_scene.rimLog[part]&&ls_scene.rimLines<24){
            char msg[224];
            snprintf(msg,sizeof msg,"LS CLIP id=%u part=%x age=%.2f path=%d requested=%u posted=%d budget=%u rgba=%d,%d,%d,%.3f energy=%.4f blade=%u",
                    carrier->id,mask,carrier->age,ls_equipped_rim.path,ls_equipped_rim.n,n,budget,
                    (int)key.rgb.x,(int)key.rgb.y,(int)key.rgb.z,key.w,key.intensity*key.blend,p->blade);
            host->log(host,n<0?2:1,msg);
            ls_scene.rimLog[part]=carrier->seed;
            ls_scene.rimLines++;
        }
        if(n<0)return total;
    }
    /* Weapon Gla is a separate, masked body channel. _RimEmissive
       changes no rank property. Submit Gla once, only on the drawn
       blade, with what remains after the action-specific surfaces. */
    if(p->blade&&p->blade<LS_LEN(ls_gla_levels)&&used+total<RM_SCENE_MAX_VERTICES_V1){
        unsigned available=RM_SCENE_MAX_VERTICES_V1-used-total;
        int n=reuse?ls_gla_post(p,held,available):ls_gla_draw(p,available);
        if(n<0)ls_scene.rimFailed++;
        else total+=(unsigned)n;
    }
    return total;
}
