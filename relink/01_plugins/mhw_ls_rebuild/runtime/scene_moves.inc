/* Dispatch after GU has resolved its debit and the actual action, so the
 * same motion on a dry opener never acquires a powered effect. */
static int ls_fire(void *a,unsigned slot,unsigned id,float f,float start,float latest){
    unsigned mask=1u<<slot;
    if(f<start||(lsfx.emitted&mask))return 0;
    if(f-start>latest){lsfx.emitted|=mask;return 0;}
    if(!ls_emit(a,id,f-start,0,LS_CAST))return 0;
    lsfx.emitted|=mask;
    return 1;
}
static int ls_edge(void *a,unsigned motion,unsigned act,float f){
    if(!ls_on(a)||!sv.paid||u16(a,STATE)!=16)return 0;
    unsigned raw=*(const uint16_t *)((uptr)a+MOTION);
    if(raw>=0x560&&raw<=0x562)motion=0x599+2*(raw-0x560);
    unsigned landing=w_rise_air_landing(act,motion);
#define BODY(key) ls_fire(a,6,100,f,LS_BODY_##key,6.f)
#define EDGE(n,s) ls_fire(a,s,n,f,LS_EDGE_##n,4.f)
    if(act==WORLD_DIVIDING_ACTION&&w_dividing_motion(motion)){
        f-=w_dividing_recovery_offset(motion);
        BODY(SPLIT);EDGE(17,0);
    }else if(landing){
        f-=w_rise_air_landing_offset(landing,motion);
        if(w_rise_air_landing_family(landing)==RISE_LAND_LOW){
            if(raw==0x51d)return 0;
            EDGE(26,0);
        }else EDGE(22,0);
    }else switch(motion){
        case 0x568:BODY(I);EDGE(10,0);break;
        case 0x56a:BODY(II);EDGE(11,0);break;
        case 0x56c:BODY(III);EDGE(12,0);EDGE(13,1);EDGE(14,2);break;
        case 0x57f:case 0x529:if(act!=30)return 0;BODY(ROUND);EDGE(15,0);break;
        case 0x582:case 0x583:BODY(UPPER);EDGE(16,0);break;
        case WORLD_RECKONING_MOTION:BODY(RECKON);EDGE(18,0);EDGE(19,1);break;
        case 0x599:BODY(AIR1);EDGE(27,0);break;
        case 0x59b:BODY(AIR2);EDGE(20,0);EDGE(21,1);break;
        case 0x59d:BODY(AIR3);EDGE(23,0);EDGE(24,1);EDGE(25,2);break;
        default:return 0;
    }
#undef EDGE
#undef BODY
    return 1;
}
static void ls_create_line(void *a,unsigned src,float f){
    unsigned sakura=src==W_SAKURA_DRAW;
    float age=f-(sakura?LS_SAKURA_THREAD:LS_KICK_THREAD);
    if(age<0||!ls_on(a))return;
    const float *root=world_bone(a,0),*hand=world_bone(a,sakura?12:8);
    if(!root||!hand)return;
    if(lsfx.threadSource!=src){
        ls_vec(lsfx.base,root+12);
        lsfx.threadSource=src;
    }
    float t=age/(sakura?LS_SAKURA_TRAVEL:LS_KICK_TRAVEL);
    if(t>1)t=1;
    float sn=world_sin(sv.heading),cs=world_sin(sv.heading+16384);
#define LS_WPOS(axis) (sakura?LS_SAKURA_START_##axis+(LS_SAKURA_END_##axis-LS_SAKURA_START_##axis)*t:LS_KICK_START_##axis+(LS_KICK_END_##axis-LS_KICK_START_##axis)*t)
    float x=LS_WPOS(X),z=LS_WPOS(Z);
    float *end=lsfx.pose.line[LS_PATH-1];
    end[0]=lsfx.base[0]+sn*z+cs*x;
    end[1]=lsfx.base[1]+LS_WPOS(Y);
    end[2]=lsfx.base[2]+cs*z-sn*x;
#undef LS_WPOS
    lsfx.pose.flight=age;
    lsfx.pose.wire=2;
    ls_vec(lsfx.pose.line[0],hand+12);
}
static void ls_moves(void *a,unsigned active,unsigned motion,unsigned act,float f){
    unsigned state=u16(a,STATE),drawn=byte(a,DRAWN)&1,src=world.source;
    unsigned fresh=lsfx.bind!=bind_generation||motion!=lsfx.motion||lsfx.frame<0||f+.05f<lsfx.frame;
    if(fresh){
        lsfx.action++;
        lsfx.bind=bind_generation;lsfx.motion=motion;lsfx.emitted=0;
    }
    LsPacket *p=&lsfx.pose;
    p->frame=f;p->action=lsfx.action;
    p->mode=!active&&state==1&&act==0?LS_SHOW_IDLE:0;
    p->rank=sv.tier;
    p->blade=drawn?word(a,0x3330):0;
    /* Only natural F0 detaches own a finish. Losing the cast to damage,
       a menu or an area transition must not mint one. */
    unsigned cast=active&&world.move==W_SILK;
    if(lsfx.threadSource&&(!cast||src!=lsfx.threadSource||fresh)){
        if(cast&&f<4&&((lsfx.threadSource==W_SAKURA_DRAW&&src==W_SAKURA_CUT)||
                      (lsfx.threadSource==W_KICK_DRAW&&src==W_KICK_LEAP))){
            ls_emit(a,50022,f,p->line[LS_PATH-1],LS_SHELL);
            ls_emit(a,50023,f,p->line[LS_PATH-1],LS_SHELL);
        }
        lsfx.threadSource=0;
    }
    lsfx.frame=f;
    lsfx.edge=0;
    unsigned hold=0,closing=0;
    int success=world.counter_success||world_counter_seen;
    if(active&&world.move==W_SCROLL_SWAP){
        if(src==W_SWAP_SHEATHED)lsfx.disarmed=1;
        if(lsfx.disarmed&&w_swap_is_evade(src))ls_fire(a,10,9000,f,0,3);
    }else lsfx.disarmed=0;
    if(active&&world.move==W_BIG){
        p->mode|=LS_SHOW_IAI|LS_SHOW_CLICK;
        if(f<18)ls_fire(a,0,300,f,0,4);
        if(success){
            ls_fire(a,1,310,f,18,4);
            ls_fire(a,2,100,f,LS_BODY_IAI,4);
            ls_fire(a,3,500,f,LS_IAI_CUT,4);
        }
    }else if(active&&world.move==W_SMALL){
        p->mode|=LS_SHOW_CLICK;
    }else if(active&&world.move==W_SHEATHE){
        unsigned fast=world.slot==WORLD_IAI_SHEATHE_FAST_SLOT;
        float gather=fast?LS_QUICK_GATHER:LS_NORMAL_GATHER;
        float end=fast?LS_QUICK_GATHER_END:LS_NORMAL_GATHER_END;
        float seat=fast?LS_QUICK_CLICK:LS_NORMAL_CLICK;
        if(f>=gather&&f<=end){
            p->mode|=LS_SHOW_GATHER;
            ls_fire(a,0,10200,f,gather,32);
        }
        if(f>=seat){
            p->mode|=LS_SHOW_CLICK;
            ls_fire(a,1,10201,f,seat,4);
        }
    }else if(active&&world.move==W_FORESIGHT){
        if(world.foresight_gauge)ls_fire(a,0,300,f,LS_FORESIGHT,4);
        if(success)ls_fire(a,1,310,f,48,4);
    }else if(active&&world.move==W_SACRED){
        unsigned level=world.sacred_charge;
        if(src==W_SACRED_CLOSE){
            closing=1;
            if(word(a,0x3330)){
                ls_fire(a,0,300,f,0,5);
                if(f>=LS_SACRED_HOLD&&f<LS_SACRED_HOLD_END){
                    p->mode|=LS_SHOW_SACRED;
                    ls_fire(a,1,16000,f,LS_SACRED_HOLD,110);
                }
            }
            if(f>=LS_SACRED_HOLD_END){
                p->mode|=LS_SHOW_GATHER;
                ls_fire(a,2,2020,f,LS_SACRED_HOLD_END,29);
            }
        }else if(src==W_SACRED_MANUAL)ls_fire(a,0,300,f,0,4);
        else if(src==W_SACRED_AUTO)ls_fire(a,0,310,f,0,4);
        else if(src==W_SACRED_CHARGE||src==W_SACRED_CHARGE_LOOP||w_sacred_is_step(src)){
            p->mode|=LS_SHOW_CHARGE|LS_SHOW_CLICK;
            if(lsfx.closing&&src==W_SACRED_CHARGE)ls_fire(a,0,2021,f,0,4);
            if(level&&level<=3){
                p->rank=hold=level;
                if(lsfx.charge!=hold)ls_emit(a,1999+hold,0,0,LS_CAST);
            }
        }else if(src==W_SACRED_RELEASE){
            p->mode|=LS_SHOW_RELEASE;
            if(level<=3)ls_fire(a,0,2010+(level>1?level-1:0),f,0,4);
            ls_fire(a,1,553,f,LS_SACRED_1,4);
        }else if(src==W_SACRED_FINISH){
            p->mode|=LS_SHOW_RELEASE;
            ls_fire(a,0,552,f,LS_SACRED_2,4);
        }else if(src==W_SACRED_FINAL){
            p->mode|=LS_SHOW_RELEASE;
            ls_fire(a,0,551,f,LS_SACRED_3A,4);
            ls_fire(a,1,550,f,LS_SACRED_3B,4);
        }
    }else if(active&&world.move==W_SILK){
        if(src==W_KICK_DRAW||src==W_SAKURA_DRAW){
            ls_create_line(a,src,f);
            if(src==W_SAKURA_DRAW)ls_fire(a,6,100,f,LS_SAKURA_PAID,4);
        }else if(src==W_TEMPERED){
            if(f>=LS_TEMPERED_THREAD&&f<LS_TEMPERED_THREAD_END){
                p->wire=1;p->flight=f-LS_TEMPERED_THREAD;
            }
            p->mode|=LS_SHOW_TEMPERED;
            ls_fire(a,0,300,f,LS_TEMPERED_BEGIN,4);
            if(success)ls_fire(a,1,34030,f,LS_TEMPERED_ARM,4);
            ls_fire(a,2,30,f,success?LS_TEMPERED_HIT:LS_TEMPERED_MISS,4);
        }else if(src==W_SERENE_WAIT){
            p->mode|=LS_SHOW_WEB;
            ls_fire(a,0,34020,f,0,4);
        }else if(src==W_SERENE_STRIKE){
            ls_fire(a,0,14000,f,LS_SERENE_CUT,4);
        }else if(src==W_KICK_HELM_LAND&&f<LS_HELM_CUT_END){
            ls_fire(a,0,10100,f,LS_HELM_CUT,5);
        }else if(src==W_SAKURA_END){
            ls_fire(a,0,9001,f,LS_SAKURA_END,4);
        }else if(src==W_HARVEST){
            p->mode|=LS_SHOW_CAST;
            ls_fire(a,0,3010,f,0,4);
            ls_fire(a,1,3011,f,86,4);
        }
    }else if(!active){
        lsfx.edge=ls_edge(a,motion,act,f);
        if(state==1&&act==1&&motion==0x502)ls_fire(a,10,9000,f,LS_DRAW,4);
        if(rise_normal_sheathe(a,motion)){
            float at=motion==WORLD_RISE_SHEATHE_MOTION?0:motion==0x509?LS_HIDE_MOVE:LS_HIDE;
            ls_fire(a,10,9001,f,at,4);
        }
    }
    if(!lsfx.previous_drawn&&drawn&&state==16&&(!active||world.move==W_DRAW_DOUBLE))
        ls_emit(a,9000,0,0,LS_CAST);
    lsfx.previous_drawn=drawn;lsfx.charge=hold;lsfx.closing=closing;
}
static void ls_field(void *a){
    LsPacket *p=&lsfx.pose;
    p->field=0;p->connected=0;
    if(world_harvest.actor!=a||world_harvest.area!=lsfx.area||world_harvest.frames<=0)return;
    p->field=world_harvest.cast_serial;
    p->fieldAge=5400.f-world_harvest.frames;
    p->warning=sv.moon.warning;
    ls_vec(p->center,world_harvest.center);
    if(p->frame>=84&&p->frame<90&&p->field!=lsfx.field&&(p->mode&LS_SHOW_CAST)){
        if(ls_emit(a,3012,p->frame-84,p->center,LS_RIM_FX))lsfx.field=p->field;
    }
    if(sv.moon.serial!=p->field||sv.moon.scanned!=LS_RIM)return;
    for(unsigned j=0;j<LS_RIM/32;j++)p->terrain[j]=0;
    for(unsigned k=0;k<LS_RIM;k++){
        p->ground[k]=harvest_spokes[k].height[20];
        if(!sv.moon.connected[k])continue;
        p->terrain[k>>5]|=1u<<(k&31);
        p->connected++;
    }
}
/* A camera update may be repeated. Capture the post-shake view once per
 * sample and pair it only with this quest's active, local human hunter. */
static void ls_camera(void *view){
    void *a=lsfx.actor;
    if(!a||a!=sv.actor||!view||word(view,0x85c)!=(uptr)a||lsfx.last==lsfx.touched)return;
    if(a!=world_scroll_actor()||byte(a,AREA)!=lsfx.area||(short)u16(a,HP)<=0){ls_drop();return;}
    LsPacket *p=&lsfx.pose;
    p->valid=(1u<<LS_ROOT)|(1u<<LS_POINT);
    p->owner=(uptr)a;
    p->sample=lsfx.last=lsfx.touched;
    p->clock=world_elapsed*60.f;p->yaw=(short)u16(a,HEADING)*.000095873799f;
    for(unsigned j=0;j<15;j++)p->cam[j]=real(view,0x30+4*j);
    for(unsigned j=0;j<3;j++)p->anchors[LS_ROOT][j]=real(a,0x40+4*j);
    ls_pin(LS_COG,world_bone(a,0));ls_pin(LS_NECK,world_bone(a,3));
    ls_pin(LS_LEFT,world_bone(a,8));ls_pin(LS_RIGHT,world_bone(a,12));
    for(unsigned j=0;j<2;j++){
        void *w=(void *)(uptr)word(a,0x23a0+4*j);
        if(w&&word(w,0x30)==(uptr)a)ls_pin(LS_BLADE+j,world_raw_bone(w,0));
    }
    if(!p->wire&&lsfx.travelJoint&&lsfx.travel==sample_sequence){
        unsigned joint=lsfx.travelJoint==8?LS_LEFT:LS_RIGHT;
        if(p->valid&(1u<<joint)){
            p->wire=2;
            p->flight=lsfx.travelAge;
            ls_vec(p->line[0],p->anchors[joint]);
            ls_vec(p->line[LS_PATH-1],lsfx.travelPoint);
        }
    }
    if(lsfx.ready)ls_field(a);
    lsfx.pending=1;
}
static void ls_present(void){
    if(!lsfx.actor)return;
    unsigned s=std_quest_stage();
    if((s!=1&&s!=2)||!rise_ls_control_mode||lsfx.actor!=world_scroll_quest_actor()||sv.actor!=lsfx.actor){
        ls_drop();return;
    }
    if(!lsfx.pending)return;
    lsfx.pending=0;
    if(world_scroll_menu_open()||forge_graphics_isMenuOpen()){
        lsfx.pose.n=0;return;
    }
    lsfx.ready=ls_scene_frame(&lsfx.pose)!=0;
    lsfx.pose.n=0;
}
