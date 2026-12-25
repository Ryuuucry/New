import json,numpy as np,soundfile as sf
from scipy.signal import butter,sosfiltfilt
SR=48000;W=json.load(open('audio/vo_words.json'));C=json.load(open('audio/mix_plan_v2.json'))['cues'];y,_=sf.read('audio/mix.wav');v,_=sf.read('public/audio/voice.wav');m=y.mean(1);v=v.mean(1)
g=np.dot(m,v)/np.dot(v,v);H=butter(8,2000,'high',fs=SR,output='sos');h=sosfiltfilt(H,m);vh=sosfiltfilt(H,v)*g;db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-12)
# true pause = 20 ms windows where voice.wav itself is silent (< -60 dBFS)
n=960;K=len(m)//n;quiet=[i for i in range(K) if db(v[i*n:(i+1)*n])<-60]
cue=np.zeros(K,bool)
for c in C:cue[int(c['t']/.02):int(c['t']/.02)+30]=1
for nm,sel in (('all silent',quiet),('silent, no cue',[i for i in quiet if not cue[i]])):
    ix=np.concatenate([np.arange(i*n,(i+1)*n) for i in sel]) if sel else None
    if ix is None: print(nm,'none');continue
    e=[db(h[i*n:(i+1)*n]) for i in sel];print(nm,'sec',round(len(ix)/SR,2),'full',round(db(m[ix]),1),'>2k pooled',round(db(h[ix]),1),'median',round(np.median(e),1),'worst',round(max(e),1))
r=h-vh;e=[db(r[i*n:(i+1)*n]) for i in range(K) if not cue[i]];print('added layer >2k outside cues median',round(np.median(e),1),'worst',round(max(e),1))
