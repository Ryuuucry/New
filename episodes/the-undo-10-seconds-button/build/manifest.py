"""Rewrite assets-manifest.json so it lists only what the scene really loads."""
import json,os
P=os.environ['PROD']+'/assets-manifest.json'; m=json.load(open(P)); A=[a for a in m['assets'] if not a['id'].startswith(('kenney-','kaykit-'))]
A=[a for a in A if a['id'] not in ('sky-and-trees','steam')]; have={a['id'] for a in A}; proto=next(a for a in A if a['tag']=='blender_glb')
for i,n,u in (('office-chair','Office chair','S01-S07, S19'),('desk-lamp','Desk lamp','S01-S08, S19'),('plate','Plate','S05-S07'),('wall-shelf','Wall shelf','S18'),('wall-calendar','Wall calendar','S12'),('credit-book','Bookcase book (credit spine)','S02, S05, S19')):
    if i not in have: A.append({**proto,'id':i,'name':n,'usage':u})
for a in A:
    if a['tag']=='polyhaven_cc0': a.update(url='https://polyhaven.com/a/'+a['id'],license='CC0')
m['assets']=A; json.dump(m,open(P,'w'),indent=2); print(len(A),'assets')
