#pragma once
/* Only known GU phases. The alias slots are resolved by the caller. */
static inline unsigned ls_ear(unsigned n){return n>=12&&n<=15;}
static inline unsigned ls_hit_slot(unsigned n,unsigned m,unsigned p,unsigned phys,unsigned drawn,unsigned prev,float *f)
{
    if(!phys&&p==1){
        if((ls_ear(n)||n==80)&&m==267){
            if(*f<=26)return 405;
            float t=*f-26;
            while(t>=44)t-=44;
            *f=t*37.f/44.f;return 406;
        }
        if(drawn&&n<=1&&(m==257||m==1481||(!n&&m==256)))return 407+n;
        if(n==2&&m==258)return 409;
        if(n==3&&(m==259||m==260))return 410;
    }
    if(!phys&&p==2){
        if(n==2&&m==272&&*f>=34){*f=(*f-34)*56/42;return drawn?411:412;}
        if(n==3&&m==263&&*f>=58){*f=(*f-58)*50/34;return drawn?413:414;}
    }
    if(phys==2&&p==1){
        if(n==4&&m==261)return 415;
        if(n==5&&m==264)return 416;
        if(n==4&&m==270)return 417;
        if(n==5&&m==276)return 418;
    }
    if(phys==4&&p==2){
        if(n==4&&m==262)return 419;
        if(n==5&&m==265)return 420;
    }
    if(phys==4&&p==1){
        if(n==119&&prev==4&&m==263){*f*=108.f/92;return drawn?421:422;}
        if(n==120&&prev==5&&m==272){*f*=91.f/76;return drawn?423:424;}
    }
    return 0;
}
static inline unsigned ls_grip_hit(unsigned n,unsigned m,unsigned p,unsigned phys,unsigned prev)
{
    float f=64;
    if(ls_hit_slot(n,m,p,phys,1,prev,&f))return 1;
    if(!phys&&p==2&&(ls_ear(n)||n==80))return m==268||(ls_ear(n)&&m==0x500+403);
    if(phys==2&&p==1)return (n==25&&m==261)||(n==36&&m==264)||
        (n==6&&(m==269||m==270))||(n==7&&(m==275||m==276));
    if(phys==4&&p==2)return ((n==6||n==7)&&m==271)||(n==25&&m==284)||(n==36&&m==286);
    return phys==4&&p==3&&((n==25&&m==285)||(n==36&&m==287));
}
