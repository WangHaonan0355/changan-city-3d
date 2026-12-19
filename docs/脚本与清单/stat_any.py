import bpy, json
W='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
def stats(path):
    img=bpy.data.images.load(path); w,h=img.size; px=list(img.pixels); ch=img.channels
    x0,x1,y0,y1=360,840,35,175; luma=[]; sr=sg=sb=0.0; n=0
    for y in range(y0,y1):
        row=y*w
        for x in range(x0,x1):
            i=(row+x)*ch; r,g,b=px[i],px[i+1],px[i+2]
            sr+=r; sg+=g; sb+=b; luma.append(0.2126*r+0.7152*g+0.0722*b); n+=1
    mr,mg,mb=sr/n,sg/n,sb/n; ca=max(mr,mg,mb)-min(mr,mg,mb); cr=ca/max(mr,mg,mb)
    luma.sort()
    q=lambda p: luma[min(len(luma)-1,int(len(luma)*p))]
    ml=sum(luma)/len(luma); var=sum((v-ml)**2 for v in luma)/len(luma)
    bpy.data.images.remove(img)
    return {'mean':[round(mr,4),round(mg,4),round(mb,4)],'luma':round(ml,4),'ca':round(ca,4),'cr':round(cr,4),
            'std':round(var**0.5,4),'p90_p10':round(q(0.90)-q(0.10),4)}
out={}
for tag in ['v49','v50']:
    for v in ['1_avenue','2_lane','3_aerial','4_hanyuan']:
        import os
        p=W+tag+'_'+v+'.png'
        if os.path.exists(p):
            out[tag+'_'+v]=stats(p); print('CMP',tag,v,out[tag+'_'+v],flush=True)
json.dump(out,open(W+'cmp_v49_v50.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('CMP DONE',flush=True)
