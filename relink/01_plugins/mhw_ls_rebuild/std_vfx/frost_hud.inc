/* Coordinates in frost_hud.svg. All pieces share the resident scroll texture. */
static void ls_frost_sprite(void *draw, TextureRef tex, Vec2 p, float scale,
    float u, float v, float width, float height)
{
    u+=8.f; v+=150.f;
    ImDrawList_AddImage(draw,tex,p,(Vec2){p.x+width*scale,p.y+height*scale},
        (Vec2){u/SCROLL_WIDTH,v/SCROLL_HEIGHT},
        (Vec2){(u+width)/SCROLL_WIDTH,(v+height)/SCROLL_HEIGHT},0xffffffff);
}

static void ls_draw_frost_hud(void *draw,const Viewport *view,unsigned fill,unsigned cap)
{
    /* GU spirit blade ends at x=164 on a 960x540 canvas. Respect the
     * default centred HUD on wider displays, and leave the Wirebugs alone. */
    float s=view->size.y/2160.f;
    float margin=(view->size.x-3840.f*s)*.5f;
    float x=view->pos.x+(margin>0.f?margin:0.f)+680.f*s;
    float cy=view->pos.y+232.f*s;
    TextureRef tex=ImTextureData_GetTexRef(scroll_texture);
    ls_frost_sprite(draw,tex,(Vec2){x,cy-46.f*s},s,0,0,512,92);
    float step=380.f/cap;
    if(fill)ls_frost_sprite(draw,tex,(Vec2){x+86.f*s,cy-8.f*s},s,0,96,
        (fill<cap?fill:cap)*step,16);
    static const unsigned marks[]={15,45,80};
    for(unsigned i=0;i<3 && marks[i]<cap;++i){
        float dx=x+(86.f+marks[i]*step)*s;
        ls_frost_sprite(draw,tex,(Vec2){dx-16.f*s,cy-20.f*s},s,512,i?50:2,32,40);
    }
}
