extern unsigned ml_install(unsigned);
extern void ml_ls_draw_overlay(unsigned),ml_ls_hud_settings(void),ml_pad_refresh(void*);
extern void ml_ls_scroll_animation(unsigned),ml_std_after_update(void);
typedef struct {unsigned w[6];} Hook;
extern Hook forge_hook_create(void*,void*,void**);
static unsigned (*original)(void*);
static unsigned sample(void *a){
    unsigned v=original(a);
    ml_pad_refresh(a);
    return v;
}
static unsigned visible;
void ml_scroll_hint(unsigned page){ml_ls_scroll_animation(page);}
void ml_scroll_on_hud(unsigned page,unsigned ignored){visible=page;}
#define API __attribute__((visibility("default")))
API unsigned init(void){
    if(!ml_install(0x200000))return 0;
    forge_hook_create((void*)0x5de064,sample,(void**)&original);
    return original!=0;
}
API void update(void){ml_std_after_update();}
API void render(void){unsigned scroll=visible;visible=0;ml_ls_draw_overlay(scroll);}
API void editor(void){ml_ls_hud_settings();}

// Replay the displaced MOVW and LDRSH at the part-damage accumulator, resume at PC+8.
API __attribute__((naked)) void hp_resume(void){
    __asm__ volatile("movw r0,#0x5d66\nldrsh r0,[r1,r0]\nmovw r12,#0x8aec\nmovt r12,#0x29\nbx r12");
}
