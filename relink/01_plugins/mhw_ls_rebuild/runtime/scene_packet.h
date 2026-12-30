/* Shared by the ARM gameplay adapter and native compositor. The host revalidates the
 * current actor address before reading equipment. No retained guest pointers. */
#pragma once
enum {LS_EVENTS=16,LS_RIM=128,LS_PATH=13};
enum {LS_POINT,LS_ROOT,LS_COG,LS_NECK,LS_LEFT,LS_RIGHT,LS_BLADE,LS_SHEATH,LS_ANCHORS};
enum {LS_SHOW_IDLE=1,LS_SHOW_CLICK=2,LS_SHOW_WEB=4,LS_SHOW_TEMPERED=8,
      LS_SHOW_SACRED=16,LS_SHOW_WAIT=32,LS_SHOW_MOON=64,LS_SHOW_GATHER=128,
      LS_SHOW_IAI=256,LS_SHOW_CAST=512,LS_SHOW_CHARGE=1024,LS_SHOW_RELEASE=2048};
enum {LS_CAST=1,LS_HELM=2,LS_RIM_FX=3,LS_SHELL=4};
typedef struct {
    unsigned id,kind;
    float age,origin[3];
} LsEvent;
typedef struct {
    unsigned epoch,sample,action,mode,rank,n,valid,wire,owner,blade;
    float clock,frame,yaw,cam[15];
    float anchors[LS_ANCHORS][3],axes[2][9];
    LsEvent events[LS_EVENTS];
    float line[LS_PATH][3],flight;
    unsigned field,connected,warning;
    float fieldAge,center[3],ground[LS_RIM];
    unsigned terrain[LS_RIM/32];
} LsPacket;
_Static_assert(sizeof(unsigned)==4 && sizeof(float)==4 && sizeof(LsPacket)<=2048,"LS pose layout");
