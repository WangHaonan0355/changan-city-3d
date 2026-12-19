#!/usr/bin/env python3
"""Cinematic color grade and editorial titles for the Tang Chang'an V8 palace renders."""
from PIL import Image, ImageEnhance, ImageDraw, ImageFont, ImageFilter
import numpy as np, os, subprocess
ROOT='/workspace/changan_fullscale'
SOURCES=[
 ('tang_changan_v7_city_cinematic_raw.png','tang_changan_v8_city_cinematic.png','唐长安','9.6 × 8.5 km · 108坊 · 大明宫位于东北城外','THE TANG CAPITAL'),
 ('tang_changan_v8_taiji_cinematic_raw.png','tang_changan_v8_taiji_cinematic.png','太极宫','承天门 · 太极殿 · 两仪殿','THE IMPERIAL AXIS'),
 ('tang_changan_v8_daming_cinematic_raw.png','tang_changan_v8_daming_cinematic.png','大明宫','丹凤门 · 含元殿 · 宣政殿 · 太液池','PALACE BEYOND THE WALL'),
]
FONT_CJK=subprocess.check_output(['fc-match','-f','%{file}','Noto Serif CJK SC'],text=True).strip()
FONT_LATIN=subprocess.check_output(['fc-match','-f','%{file}','Noto Sans'],text=True).strip()
def font(path,size): return ImageFont.truetype(path,size=size)
def grade(im,seed):
    im=im.convert('RGB')
    a=np.asarray(im,dtype=np.float32)/255.0
    # A restrained filmic S-curve, warm sunlit stone, and cool blue shadows.
    a=np.clip(.5+(a-.5)*1.17,0,1)
    a=np.power(a,0.96)
    lum=.2126*a[:,:,0]+.7152*a[:,:,1]+.0722*a[:,:,2]
    mean=a.mean(axis=2,keepdims=True)
    a=mean+(a-mean)*1.16
    shadow=np.clip((.62-lum)/.62,0,1)[...,None]
    high=np.clip((lum-.34)/.66,0,1)[...,None]
    a+=shadow*np.array([.004,.012,.030],dtype=np.float32)
    a+=high*np.array([.032,.012,-.012],dtype=np.float32)
    h,w=a.shape[:2]
    yy,xx=np.mgrid[0:h,0:w]
    nx=(xx-(w-1)/2)/(w*.5); ny=(yy-(h-1)/2)/(h*.5)
    radial=np.sqrt(nx*nx+ny*ny)
    vignette=np.clip(1-.16*np.clip((radial-.12)/.95,0,1)**1.65,.78,1)[...,None]
    a*=vignette
    lum2=a.mean(axis=2)
    glow=np.clip((lum2-.77)/.23,0,1)
    glow_img=Image.fromarray(np.uint8(glow*255)).filter(ImageFilter.GaussianBlur(radius=max(4,w/360)))
    glow_a=np.asarray(glow_img,dtype=np.float32)[...,None]/255.0
    a+=glow_a*np.array([.021,.012,.004],dtype=np.float32)
    rng=np.random.default_rng(seed)
    a+=rng.normal(0,.0016,(h,w,1)).astype(np.float32)
    return Image.fromarray(np.uint8(np.clip(a,0,1)*255),'RGB')
def title_card(im,title,subtitle,kicker,seed):
    im=grade(im,seed).convert('RGBA'); w,h=im.size
    arr=np.zeros((max(1,int(h*.22)),w,4),dtype=np.uint8)
    band_h=arr.shape[0]
    al=np.linspace(178,0,band_h,dtype=np.float32)
    al=(al*(1-np.linspace(0,1,band_h)**1.5)).clip(0,178).astype(np.uint8)
    arr[:,:,0]=7; arr[:,:,1]=12; arr[:,:,2]=19; arr[:,:,3]=al[:,None]
    band=Image.fromarray(arr,'RGBA'); im.alpha_composite(band,(0,0))
    draw=ImageDraw.Draw(im)
    title_f=font(FONT_CJK,max(48,int(h*.064)))
    sub_f=font(FONT_CJK,max(20,int(h*.026)))
    en_f=font(FONT_LATIN,max(15,int(h*.020)))
    note_f=font(FONT_CJK,max(15,int(h*.017)))
    x=int(w*.048); y=int(h*.037)
    draw.text((x,y),title,font=title_f,fill=(245,229,199,255),stroke_width=1,stroke_fill=(18,18,18,150))
    box=draw.textbbox((x,y),title,font=title_f,stroke_width=1)
    draw.text((x,box[3]+int(h*.006)),subtitle,font=sub_f,fill=(235,225,209,245))
    label=kicker.upper(); label_w=draw.textbbox((0,0),label,font=en_f)[2]
    draw.text((w-int(w*.05)-label_w,int(h*.07)),label,font=en_f,fill=(218,184,132,245))
    line_y=int(h*.18); draw.line((x,line_y,x+int(w*.145),line_y),fill=(205,151,87,230),width=max(2,w//1150))
    note='遗址与文献锚点 + 低置信度游戏视觉复原'
    nw=draw.textbbox((0,0),note,font=note_f)[2]
    draw.text((w-int(w*.045)-nw,h-int(h*.045)-note_f.size),note,font=note_f,fill=(238,231,215,230))
    return im.convert('RGB')
finished=[]
for i,(src,dst,title,sub,kicker) in enumerate(SOURCES):
    srcp=os.path.join(ROOT,src); outp=os.path.join(ROOT,dst)
    if not os.path.exists(srcp): raise FileNotFoundError(srcp)
    im=Image.open(srcp)
    final=title_card(im,title,sub,kicker,202610+i)
    final.save(outp,'PNG',optimize=True,compress_level=7)
    finished.append((outp,final))
    print('STILL_DONE',outp,final.size,os.path.getsize(outp),flush=True)
city,taiji,daming=[x[1] for x in finished]
W=2400; pad=42; gap=28; header=118; footer=72; content=W-2*pad
city_h=round(content*city.height/city.width)
city_tile=city.resize((content,city_h),Image.Resampling.LANCZOS)
small_w=(content-gap)//2; small_h=round(small_w*taiji.height/taiji.width)
t1=taiji.resize((small_w,small_h),Image.Resampling.LANCZOS)
t2=daming.resize((small_w,small_h),Image.Resampling.LANCZOS)
H=header+city_h+gap+small_h+footer
sheet=Image.new('RGB',(W,H),(10,14,19)); d=ImageDraw.Draw(sheet)
d.text((pad,22),'唐长安 · 太极宫与大明宫',font=font(FONT_CJK,42),fill=(244,226,195))
eng='CINEMATIC PALACE RECONSTRUCTION  /  V8'
eng_f=font(FONT_LATIN,21); eng_w=d.textbbox((0,0),eng,font=eng_f)[2]
d.text((W-pad-eng_w,48),eng,font=eng_f,fill=(197,158,106))
y=header; sheet.paste(city_tile,(pad,y)); y+=city_h+gap
sheet.paste(t1,(pad,y)); sheet.paste(t2,(pad+small_w+gap,y))
footer_text='保留约 9.6 × 8.5 km 城市基线与 108 坊 | 太极宫在宫城内 · 大明宫为东北侧城外宫苑'
d.text((pad,H-footer+12),footer_text,font=font(FONT_CJK,20),fill=(208,202,189))
trip=os.path.join(ROOT,'tang_changan_v8_palace_cinematic_triptych.png')
sheet.save(trip,'PNG',optimize=True,compress_level=7)
print('TRIPTYCH_DONE',trip,sheet.size,os.path.getsize(trip),flush=True)
