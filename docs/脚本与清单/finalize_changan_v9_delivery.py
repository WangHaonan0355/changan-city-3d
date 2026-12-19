#!/usr/bin/env python3
import os,json,math,random,zipfile,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
R='/workspace/changan_fullscale';M=R+'/game_world_manifest_v9.json'
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
if not os.path.exists(FONT):FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
shots=[
 ('city','tang_changan_v9_city_cinematic_raw.png','tang_changan_v9_city_cinematic.png','长安城 · 全城建立镜头','9.6 × 8.5 km  ·  108 坊  ·  自由探索世界'),
 ('taiji','tang_changan_v9_taiji_cinematic_raw.png','tang_changan_v9_taiji_cinematic.png','太极宫 · 中轴礼制空间','承天门  —  太极殿  —  两仪殿  ·  游戏重建'),
 ('daming','tang_changan_v9_daming_cinematic_raw.png','tang_changan_v9_daming_cinematic.png','大明宫 · 含元殿朝会区','丹凤门  —  含元殿  —  宣政殿  ·  游戏重建'),
 ('market','tang_changan_v9_west_market_cinematic_raw.png','tang_changan_v9_west_market_cinematic.png','西市 · 棚肆与烟火街巷','城市商业生活尺度  ·  静态游戏场景'),
 ('pagoda','tang_changan_v9_pagoda_cinematic_raw.png','tang_changan_v9_pagoda_cinematic.png','大慈恩寺 · 大雁塔','寺院入口、塔院与城市街坊  ·  游戏重建'),
 ('courtyard','tang_changan_v9_courtyard_cinematic_raw.png','tang_changan_v9_courtyard_cinematic.png','坊062 · 院落生活','住宅院落、门廊、器物与生活比例'),
 ('qujiang','tang_changan_v9_qujiang_cinematic_raw.png','tang_changan_v9_qujiang_cinematic.png','曲江池 · 湖岸与栈桥','水岸园林、桥梁、小舟和疏林  ·  游戏重建')]

def grade(img,seed):
    a=np.asarray(img.convert('RGB'),dtype=np.float32)/255.0
    h,w=a.shape[:2];lum=a.mean(axis=2,keepdims=True)
    a=(a-.43)*1.055+.43
    lum=np.clip(lum,0,1);shadow=(1-lum)**2;highlight=lum**2
    a[:,:,0]+=0.012*highlight[:,:,0]-0.003*shadow[:,:,0]
    a[:,:,1]+=0.004*highlight[:,:,0]+0.001*shadow[:,:,0]
    a[:,:,2]+=0.002*shadow[:,:,0]-0.010*highlight[:,:,0]
    gray=a.mean(axis=2,keepdims=True);a=gray+(a-gray)*1.055
    yy,xx=np.mgrid[0:h,0:w];nx=(xx-w*.5)/(w*.72);ny=(yy-h*.5)/(h*.72)
    vig=np.clip(1-.055*(nx*nx+ny*ny),.92,1.0);a*=vig[:,:,None]
    rng=np.random.default_rng(seed);a+=rng.normal(0,.00135,(h,w,1))
    a=np.clip(a,0,1)
    return Image.fromarray((a*255+.5).astype(np.uint8),'RGB').filter(ImageFilter.UnsharpMask(radius=1.15,percent=38,threshold=3))

def title_card(img,title,sub,index):
    im=img.convert('RGB');w,h=im.size;band=min(168,max(130,int(h*.13)))
    overlay=Image.new('RGBA',(w,h),(0,0,0,0));pix=np.zeros((band,w,4),dtype=np.uint8)
    for y in range(band):pix[y,:,0:3]=(8,13,17);pix[y,:,3]=int(205*(.38+.62*y/(band-1)))
    strip=Image.fromarray(pix,'RGBA');overlay.alpha_composite(strip,(0,h-band))
    d=ImageDraw.Draw(overlay);pad=max(40,int(w*.035));gold=(202,165,93,255)
    d.rounded_rectangle((pad,h-band+27,pad+7,h-27),radius=3,fill=gold)
    ftitle=ImageFont.truetype(FONT,max(30,int(h*.048)));fsub=ImageFont.truetype(FONT,max(18,int(h*.020)));fsmall=ImageFont.truetype(FONT,max(15,int(h*.016)))
    d.text((pad+28,h-band+26),title,font=ftitle,fill=(245,239,225,255),stroke_width=0)
    d.text((pad+30,h-band+29+ftitle.size),sub,font=fsub,fill=(191,199,202,255))
    label=f'长安自由探索  /  V9       {index:02d} · 07'
    box=d.textbbox((0,0),label,font=fsmall);d.text((w-pad-(box[2]-box[0]),h-band+40),label,font=fsmall,fill=(211,185,134,255))
    return Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')

manifest=json.load(open(M,encoding='utf-8'));validation={'rendered':[],'failures':[]}
final_imgs={}
for i,(key,src,dst,title,sub) in enumerate(shots,1):
    sp=os.path.join(R,src);dp=os.path.join(R,dst)
    if not os.path.exists(sp):validation['failures'].append('missing '+sp);continue
    im=Image.open(sp);out=title_card(grade(im,i*1729),title,sub,i);out.save(dp,'PNG',compress_level=3)
    final_imgs[key]=out;validation['rendered'].append({'key':key,'path':dp,'size':list(out.size),'bytes':os.path.getsize(dp)})

# Seven-frame cinematic contact sheet with a panorama opener and a 3x2 gallery.
if len(final_imgs)==7:
    W=2400;pad=54;gap=32;header=150;city_h=1360;card_w=(W-2*pad-2*gap)//3;card_h=384
    H=header+city_h+gap+2*card_h+pad
    board=Image.new('RGB',(W,H),(13,17,21));d=ImageDraw.Draw(board)
    fs=ImageFont.truetype(FONT,46);fs2=ImageFont.truetype(FONT,19)
    d.text((pad,34),'唐长安 V9  /  可探索电影级世界',font=fs,fill=(245,239,225))
    d.text((W-pad-470,64),'全城 · 宫殿 · 市集 · 园林',font=fs2,fill=(193,163,107))
    # Hero city image, fit without cropping.
    hero=final_imgs['city'].copy();hero.thumbnail((W-2*pad,city_h),Image.Resampling.LANCZOS)
    hx=(W-hero.width)//2;hy=header+(city_h-hero.height)//2;board.paste(hero,(hx,hy))
    # Gallery six secondary views; contain preserves all architecture.
    gallery=[('taiji','太极宫'),('daming','大明宫'),('market','西市'),('pagoda','大慈恩寺·大雁塔'),('courtyard','坊内院落'),('qujiang','曲江池')]
    y0=header+city_h+gap
    for j,(key,label) in enumerate(gallery):
        col=j%3;row=j//3;x=pad+col*(card_w+gap);y=y0+row*(card_h+gap)
        d.rounded_rectangle((x,y,x+card_w,y+card_h),radius=7,outline=(169,137,84),width=2)
        photo=final_imgs[key].copy();photo.thumbnail((card_w-16,card_h-54),Image.Resampling.LANCZOS)
        px=x+(card_w-photo.width)//2;py=y+7+(card_h-54-photo.height)//2;board.paste(photo,(px,py))
        d.rectangle((x+1,y+card_h-44,x+card_w-1,y+card_h-1),fill=(20,25,29));d.text((x+14,y+card_h-39),label,font=fs2,fill=(240,230,210))
    contact=os.path.join(R,'tang_changan_v9_cinematic_contact_sheet.png');board.save(contact,'PNG',compress_level=3)
    validation['contact_sheet']={'path':contact,'size':list(board.size),'bytes':os.path.getsize(contact)}
    manifest.setdefault('project_files',{})['cinematic_contact_sheet']=contact

manifest.setdefault('content_additions',{})['cinematic_finishing']={'grade':'subtle warm-highlight/cool-shadow, restrained contrast, fine grain, moderate edge falloff and shot title cards','all_raw_renders_preserved':True}
with open(M,'w',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)

readme='''# 唐长安 V9｜超大可探索电影级地图\n\n## 核心交付\n- `tang_changan_free_explore_v9_explorable_cinematic.blend`：V9 Blender 可编辑主工程，保存时默认使用全城斜俯建立镜头。\n- `tang_changan_v9_full_world.glb`：整座静态世界合并 GLB。\n- `tang_changan_v9_world_tiles.zip`：12 个真实空间分区的 GLB ZIP；亦可从 `tiles_v9/` 逐块读取。\n- `game_world_manifest_v9.json`：108 坊、POI、路线、资产统计、12 区块边界与区块路径。\n- `tang_changan_v9_cinematic_contact_sheet.png`：全城和六组特色镜头总览。\n- `tang_changan_v9_*_cinematic.png`：全城、太极宫、大明宫、西市、大慈恩寺、坊内院落与曲江池终版静帧；同名 `_raw.png` 为未加字版原始 Blender 渲染。\n\n## 规模与优化\n- 延续约 **9.6 × 8.5 km、108 坊、19,482 栋底图房屋、4,620 个院落**及 V5–V8 水系和城市空间关系；V5–V8 基线文件未覆盖。太极宫仍位于宫城内，大明宫仍为东北城外的独立宫城。\n- 两座宫殿的主轴、殿门、屋顶、檐口和院落细节均进一步深化；主要屋面新增约 1.35 m 瓦垄间距和横向瓦沟。\n- 东西市各新增 28 组摊位、约 84 个静态人物比例参照，强化货桌、棚幔和巷道的连续感；主要十字通行线保留。\n- 曲江池用更深青色水面，并保留池岸、栈桥、舟、芦苇、疏林与灯光。电影静帧隐藏了旧的高空文字标注，POI 仍在场景和清单中。\n- **重复模型清理**：将旧迭代中偏离 POI 的重复塔体在 Blender 工程中保留但隐藏，并从电影渲染、全城 GLB 和区块 GLB 中排除，避免同一寺院出现两座叠位地标。\n- 12 个分区是实际导出的 Draco GLB，不是空壳清单；跨块大型网格做三角面裁切，小型对象按中心归属。运行时同时加载相邻块并在目标引擎复核接缝。\n\n## 历史证据边界\n历史名称、城市整体空间关系和已知宫殿/寺院序列用于叙事锚点；具体坐标、开间、屋顶、构件、塔层高度、铺装、人物、岸线、色彩、游线与灯光均为**低置信度、可替换的游戏重建**，不是考古实测、严格复原或历史定论。\n\n## 引擎集成边界\n此交付包含 Blender 静态世界、全城/分区 GLB 和 POI/路线元数据，**不是已运行的游戏**。Unity/Unreal 端仍需实现碰撞体、NavMesh、区块装卸、玩家控制、NPC 动画/逻辑、引擎 LOD 和玩法。人物目前是静态比例占位。\n'''
readme_path=os.path.join(R,'README_长安V9超大可探索电影级地图.md')
open(readme_path,'w',encoding='utf-8').write(readme)
def valid_glb_data(data):
    if len(data)<20:return False,'short'
    magic,version,length=struct.unpack('<4sII',data[:12])
    return (magic==b'glTF' and version==2 and length==len(data)),{'magic':magic.decode('ascii','ignore'),'version':version,'declared_bytes':length,'actual_bytes':len(data)}
blend_path=os.path.join(R,'tang_changan_free_explore_v9_explorable_cinematic.blend')
glb_path=os.path.join(R,'tang_changan_free_explore_v9_full_world.glb')
zip_path=os.path.join(R,'tang_changan_v9_world_tiles.zip')
checks={}
for label,path in [('blend',blend_path),('full_glb',glb_path),('tile_zip',zip_path)]:checks[label]={'exists':os.path.exists(path),'bytes':os.path.getsize(path) if os.path.exists(path) else 0}
if checks['full_glb']['exists']:
    ok,detail=valid_glb_data(open(glb_path,'rb').read());checks['full_glb']['valid_glb']=ok;checks['full_glb']['header']=detail
if checks['tile_zip']['exists']:
    with zipfile.ZipFile(zip_path) as z:
        names=[n for n in z.namelist() if n.endswith('.glb')];checks['tile_zip']['glb_count']=len(names);checks['tile_zip']['all_glb_valid']=True;checks['tile_zip']['invalid_entries']=[]
        for name in names:
            ok,detail=valid_glb_data(z.read(name))
            if not ok:checks['tile_zip']['all_glb_valid']=False;checks['tile_zip']['invalid_entries'].append({'name':name,'detail':detail})
checks['world']={'wards':manifest.get('world',{}).get('wards'),'tiles':manifest.get('world',{}).get('actual_glb_tile_count'),'market_stats':manifest.get('content_additions',{}).get('market_stats'),'duplicate_tower_handled':'duplicate_pagoda_proxy_excluded' in manifest.get('content_additions',{})}
validation['asset_checks']=checks
if not checks.get('full_glb',{}).get('valid_glb'):validation['failures'].append('invalid full-world GLB header/length')
if checks.get('tile_zip',{}).get('glb_count')!=12 or not checks.get('tile_zip',{}).get('all_glb_valid'):validation['failures'].append('tile ZIP count or GLB validation failed')
if checks['world'].get('wards')!=108 or checks['world'].get('tiles')!=12:validation['failures'].append('manifest world scale counts mismatch')
validation['blend']=os.path.join(R,'tang_changan_free_explore_v9_explorable_cinematic.blend')
validation['combined_glb']=os.path.join(R,'tang_changan_free_explore_v9_full_world.glb')
validation['tile_archive']=os.path.join(R,'tang_changan_v9_world_tiles.zip')
validation['results_json']=os.path.join(R,'v9_deliverable_validation.json')
with open(validation['results_json'],'w',encoding='utf-8') as f:json.dump(validation,f,ensure_ascii=False,indent=2)
print(json.dumps(validation,ensure_ascii=False,indent=2))
