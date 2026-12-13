/* Ordinary LS. Correct only the player translation carried by the camera.
 * Keep native orbit, input, collision distance, hitstop and attack poses. */
static struct {
    void *owner,*camera;
    unsigned area,sample,phase;
    float follow[3],last[3],shift[3];
} std_air_view;

static unsigned std_camera_wall(void *a,const float *from,const float *to){
    typedef unsigned (*Ray)(void *,const float *,const float *,unsigned,float *,float *,unsigned,unsigned);
    _Alignas(16) float hit[4]={0},normal[4]={0};
    if(((Ray)(main_base+0x49d00))(a,from,to,byte(a,AREA),hit,normal,0,16)!=1)return 0;
    float x=hit[0]-to[0],y=hit[1]-to[1],z=hit[2]-to[2];
    return x*x+y*y+z*z>36;
}
static void std_kick_camera(void *camera){
    void *a=(void *)(uptr)word(camera,0x85c);
    if(!a||world.actor!=(uptr)a||world.move!=W_SILK||!local_guild(a)||
       byte(a,AREA)!=world.epoch||(short)u16(a,HP)<=0){
        if(std_air_view.camera==camera)std_air_view.owner=0;
        return;
    }
    unsigned src=world.source;
    float f=real(a,FRAME);
    int windup=src==W_KICK_DRAW&&f>=28;
    int launch=src==W_KICK_LEAP||src==W_KICK_FALL;
    int landed=src==W_KICK_HELM_LAND||src==W_KICK_LAND||src==W_KICK_MISS;
    if(!rise_kick_air_phase(world.move,src)&&!landed&&!windup){
        std_air_view.owner=0;
        return;
    }
    if(std_air_view.owner!=a||std_air_view.camera!=camera||std_air_view.area!=world.epoch){
        if(landed)return;
        std_air_view=(__typeof__(std_air_view)){.owner=a,.camera=camera,.area=world.epoch,.sample=sample_sequence-1};
        for(unsigned k=0;k<3;k++)std_air_view.follow[k]=std_air_view.last[k]=real(a,0x40+4*k);
    }
    if(landed&&f>=16){std_air_view.owner=0;return;}
    if(std_air_view.sample!=sample_sequence){
        std_air_view.sample=sample_sequence;
        float dt=real(a,0x1c);
        if(!(dt>0&&dt<=5))dt=1;
        if(std_air_view.phase!=src){
            std_air_view.phase=src;
            log_event("std_air_view",src,u16(a,MOTION),word(camera,0x44),word(a,0x44));
        }
        for(unsigned k=0;k<3;k++){
            float current=real(a,0x40+4*k),target=current;
            if(harvest_abs(current-std_air_view.last[k])>210*dt){std_air_view.owner=0;return;}
            std_air_view.last[k]=current;
            float gain=windup?.50f:landed?.32f:launch?.32f:.20f;
            if(k==1){
                if(src==W_KICK_HIT)gain=.17f;
                if(src==W_KICK_HELM_RISE){
                    // MOT133 dips 27 GU at the junction with MOT136.
                    if(f<16){
                        gain=.20f;
                        if(target<std_air_view.follow[k])target=std_air_view.follow[k];
                    }else if(f<60)gain=f<24?.20f+.05f*(f-16):.60f;
                    else{
                        // Preview the steep, known MOT133 descent through a moving
                        // window. Never project the camera target through the floor.
                        float ground=real(a,0x10f0),sum=0;
                        for(int n=-4;n<=6;n++){
                            float y=silk_jump_origin+silk_jump_height(src,f+n);
                            sum+=y<ground?ground:y;
                        }
                        float blend=f<65?(f-60)*.2f:1;
                        target+=(sum/11-current)*blend;
                        gain=.70f;
                    }
                }else if(!landed&&!launch&&!windup&&src!=W_KICK_HIT)gain=.53f;
            }
            float remain=dt,decay=1;
            while(remain>=1){decay*=1-gain;remain-=1;}
            decay*=1-remain*gain;
            float shift=target+(std_air_view.follow[k]-target)*decay-current;
            float limit=k==1?119.f:75.f;
            if(shift>limit)shift=limit;
            if(shift< -limit)shift= -limit;
            if(landed&&f>7)shift*=(16-f)/9;
            std_air_view.shift[k]=shift;
            std_air_view.follow[k]=current+shift;
        }
    }
    _Alignas(16) float eye[4]={0},next[4]={0},aim[4]={0};
    float norm=0;
    for(unsigned k=0;k<3;k++){
        float d=std_air_view.shift[k];norm+=d*d;
        eye[k]=real(camera,0x40+4*k);next[k]=eye[k]+d;aim[k]=real(camera,0x60+4*k)+d;
    }
    if(norm<.04f||std_camera_wall(a,eye,next)||std_camera_wall(a,aim,next))return;
    for(unsigned k=0;k<3;k++){
        set_real(camera,0x40+4*k,next[k]);
        set_real(camera,0x60+4*k,aim[k]);
    }
}
