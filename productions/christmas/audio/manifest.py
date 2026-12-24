import json,sys
A=[]
def add(id,name,tag,type,usage,source,license,url=None,author=None):
    d=dict(id=id,name=name,type=type,tag=tag,source=source,license=license,usage=usage,status='planned')
    if url: d['url']=url
    if author: d['author']=author
    A.append(d)
G=[('set-capsule','Gemini capsule interior','environment','S01 S03 S06 S07 S08 S11 S13'),('set-orbit','Earth limb and star field','environment','S02 S09'),
('set-mission-control','Mission Control room','environment','S04 S05 S12'),('set-crew-quarters','Crew quarters','environment','S10'),
('prop-capsule-ext','Capsule exterior','model','S02 S09'),('prop-sleigh','Sleigh','model','S09'),('prop-pods','Eight antler pods','model','S09'),
('prop-bells','Five small bells on string','model','S07 S08 S10 S11 S13'),('prop-harmonica','Mini harmonica','model','S07 S10 S11 S13'),
('prop-floss','Dental floss strands','model','S06 S07'),('prop-mic','Radio mic and headset','model','S01 S05 S08 S11 S12 S13'),
('prop-checklist','REENTRY checklist','model','S03 S11'),('prop-mug','Coffee mug','model','S04 S12'),('prop-sketch','Sleigh sketch','model','S10')]
for i,n,t,u in G: add(i,n,'blender_glb',t,u,'Original','ORIGINAL')
P=[('hdri-night','qwantani_night_puresky','Qwantani Night (Pure Sky)','hdri','Greg Zaal, Jarod Guest','S01-S03 S06-S09 S11 S13'),
('hdri-room','small_empty_room_3','Small Empty Room 3','hdri','Sergej Majboroda','S04 S05 S10 S12'),
('tex-metal-panel','metal_plate_02','Metal Plate 02','texture','Rob Tuytel','Capsule panels'),
('tex-suit-fabric','fabric_pattern_05','Fabric Pattern 05','texture','Rob Tuytel','Couches and straps'),
('tex-floor','concrete_floor_painted','Concrete Floor Painted','texture','Rob Tuytel','S04 S05 S10 S12 floors'),
('mdl-desk','metal_office_desk','Metal Office Desk','model','Ulan Cabanilla','S04 S05 S12'),
('mdl-lamp','desk_lamp_arm_01','Desk Lamp Arm 01','model','Yann Kervran, Kuutti Siitonen','S04 S05'),
('mdl-clipboard','clipboard','Clipboard','model','ProgrammerOnCoffee','S04 S12')]
for i,s,n,t,a,u in P: add(i,n,'polyhaven_cc0',t,u,'Poly Haven','CC0','https://polyhaven.com/a/'+s,a)
E='https://github.com/12valor/3d-stickman-animation-engine'
add('cast','Styx characters (bigArms: false)','styx_builtin','character','All shots','3d-stickman-animation-engine','MIT',E,'thuann-vn')
add('sky-dome','Styx sky dome','styx_builtin','environment','S02 S09','3d-stickman-animation-engine','MIT',E,'thuann-vn')
add('sfx-tonal','Synthesized ping, beep, tone, bells, reed','original_audio','audio','audio/mix.wav','Original','ORIGINAL')
add('melody-jingle-bells','"Jingle Bells" chorus opening (own synth performance)','original_audio','audio','S11, audio/mix.wav','Traditional melody, J. L. Pierpont','PUBLIC DOMAIN','https://en.wikipedia.org/wiki/Jingle_Bells','James Lord Pierpont')
for a in A:
    if a['id'].startswith(('sfx','melody')): a['status']='used'
json.dump({'episode':'christmas','assets':A},open(sys.argv[1],'w'),indent=2)
