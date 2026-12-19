#!/usr/bin/env python3
"""Tasteful cinematic grade/title pass for V7 raw Blender renders."""
from PIL import Image, ImageEnhance, ImageDraw, ImageFont, ImageFilter
import numpy as np
import os, subprocess, random

ROOT="/workspace/changan_fullscale"
SOURCES=[
    ("tang_changan_v7_city_cinematic_raw.png","tang_changan_v7_city_cinematic.png","唐长安","9.6 × 8.5 km · 108坊 · 城外东北大明宫","CITY ESTABLISHING VIEW"),
    ("tang_changan_v7_taiji_cinematic_raw.png","tang_changan_v7_taiji_cinematic.png","太极宫","承天门 · 太极殿 · 两仪殿","THE IMPERIAL AXIS"),
    ("tang_changan_v7_daming_cinematic_raw.png","tang_changan_v7_daming_cinematic.png","大明宫","丹凤门 · 含元殿 · 宣政殿 · 太液池","THE NORTHEAST PALACE"),
]
FONT_CJK=subprocess.check_output(["fc-match","-f","%{file}","Noto Serif CJK SC"],text=True).strip()
FONT_LATIN=subprocess.check_output(["fc-match","-f","%{file}","Noto Sans"],text=True).strip()

def font(path,size): return ImageFont.truetype(path,size=size)

def grade(im,seed):
    im=im.convert("RGB")
    im=ImageEnhance.Contrast(im).enhance(1.055)
    im=ImageEnhance.Color(im).enhance(1.12)
    a=np.asarray(im,dtype=np.float32)/255.0
    # Gentle warm highlights / cool shadows, leaving geometry and visibility intact.
    lum=.2126*a[:,:,0]+.7152*a[:,:,1]+.0722*a[:,:,2]
    shadow=np.clip((.48-lum)/.48,0,1)[...,None]
    high=np.clip((lum-.36)/.64,0,1)[...,None]
    a += shadow*np.array([.008,.006,.018],dtype=np.float32)
    a += high*np.array([.026,.009,-.019],dtype=np.float32)
    mean=a.mean(axis=2,keepdims=True)
    a=mean+(a-mean)*1.035
    h,w=a.shape[:2]
    yy,xx=np.mgrid[0:h,0:w]
    nx=(xx-(w-1)/2)/(w*.5); ny=(yy-(h-1)/2)/(h*.5)
    radial=np.sqrt(nx*nx+ny*ny)
    vignette=np.clip(1-.115*np.clip((radial-.18)/.95,0,1)**1.7,.84,1)[...,None]
    a*=vignette
    # A restrained soft bloom on very bright highlights.
    lum2=a.mean(axis=2)
    glow=np.clip((lum2-.78)/.22,0,1)
    glow_img=Image.fromarray(np.uint8(glow*255)).filter(ImageFilter.GaussianBlur(radius=max(3,w/420)))
    glow_a=np.asarray(glow_img,dtype=np.float32)[...,None]/255.0
    a += glow_a*np.array([.012,.009,.004],dtype=np.float32)
    rng=np.random.default_rng(seed); a += rng.normal(0,.0020,(h,w,1)).astype(np.float32)
    return Image.fromarray(np.uint8(np.clip(a,0,1)*255),"RGB")

def add_title(im,title,subtitle,kicker,seed):
    im=grade(im,seed).convert("RGBA")
    w,h=im.size
    # Transparent dawn-shadow title band; the architectural image remains the focus.
    band_h=max(190,int(h*.19))
    overlay=Image.new("RGBA",(w,band_h),(0,0,0,0)); px=overlay.load()
    for y in range(band_h):
        alpha=int(162*(1-y/band_h)**1.65)
        for x in range(w): px[x,y]=(9,13,19,alpha)
    im.alpha_composite(overlay,(0,0))
    draw=ImageDraw.Draw(im)
    f_title=font(FONT_CJK,max(54,int(h*.061)))
    f_sub=font(FONT_CJK,max(22,int(h*.027)))
    f_kicker=font(FONT_LATIN,max(16,int(h*.018)))
    f_meta=font(FONT_CJK,max(17,int(h*.018)))
    x=int(w*.047); y=int(h*.038)
    draw.text((x,y),title,font=f_title,fill=(246,230,201,255),stroke_width=1,stroke_fill=(28,23,19,180))
    box=draw.textbbox((x,y),title,font=f_title,stroke_width=1)
    draw.text((x,box[3]+int(h*.006)),subtitle,font=f_sub,fill=(233,222,204,245))
    kicker_text=kicker.upper()
    kw=draw.textbbox((0,0),kicker_text,font=f_kicker)[2]
    draw.text((w-int(w*.047)-kw,int(h*.054)),kicker_text,font=f_kicker,fill=(218,187,139,235))
    line_y=int(h*.16)
    draw.line((x,line_y,x+int(w*.16),line_y),fill=(206,155,96,210),width=max(2,w//1200))
    meta="历史空间关系与遗址锚点 + 游戏视觉复原"
    draw.text((w-int(w*.047)-draw.textbbox((0,0),meta,font=f_meta)[2],h-int(h*.044)-f_meta.size),meta,font=f_meta,fill=(239,233,220,225))
    return im.convert("RGB")

finished=[]
for i,(src,dst,title,sub,kicker) in enumerate(SOURCES):
    src_path=os.path.join(ROOT,src); out_path=os.path.join(ROOT,dst)
    if not os.path.exists(src_path): raise FileNotFoundError(src_path)
    im=Image.open(src_path)
    final=add_title(im,title,sub,kicker,1024+i)
    final.save(out_path,format="PNG",optimize=True,compress_level=7)
    finished.append((out_path,final))
    print("STILL_DONE",out_path,final.size,os.path.getsize(out_path),flush=True)

# Three-up image: city panorama above paired palace frames.
city=finished[0][1]; taiji=finished[1][1]; daming=finished[2][1]
W=2400; pad=42; gap=28; header=118; footer=58
cw=W-2*pad; city_h=round(cw*city.height/city.width)
city_tile=city.resize((cw,city_h),Image.Resampling.LANCZOS)
small_w=(cw-gap)//2; small_h=round(small_w*9/16)
t1=taiji.resize((small_w,small_h),Image.Resampling.LANCZOS)
t2=daming.resize((small_w,small_h),Image.Resampling.LANCZOS)
H=header+city_h+gap+small_h+footer
sheet=Image.new("RGB",(W,H),(13,17,22)); d=ImageDraw.Draw(sheet)
d.text((pad,22),"唐长安 · 宫城与开放世界",font=font(FONT_CJK,42),fill=(242,226,198))
d.text((W-pad-680,46),"V7 CINEMATIC RECONSTRUCTION",font=font(FONT_LATIN,23),fill=(191,157,111))
y=header; sheet.paste(city_tile,(pad,y)); y+=city_h+gap
sheet.paste(t1,(pad,y)); sheet.paste(t2,(pad+small_w+gap,y))
d.text((pad,H-footer+12),"108坊 · 太极宫位于宫城内 · 大明宫为东北侧城外宫苑 | 精确细部为可替换游戏复原",font=font(FONT_CJK,20),fill=(202,198,188))
trip=os.path.join(ROOT,"tang_changan_v7_cinematic_triptych.png")
sheet.save(trip,optimize=True,compress_level=7)
print("TRIPTYCH_DONE",trip,sheet.size,os.path.getsize(trip),flush=True)
