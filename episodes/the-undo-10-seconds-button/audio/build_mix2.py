"""Tonal room tone + action SFX (FLAC, no noise sources) + voice, then two-pass linear loudnorm. voice.wav is read-only."""
import json,re,subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfiltfilt
SR=48000;P=Path(__file__).resolve().parent.parent;SFX=P/'assets/sfx2';SFX.mkdir(parents=True,exist_ok=True)
W=json.load(open(P/'audio/vo_words.json'));V,_=sf.read(P/'public/audio/voice.wav',always_2d=True);N=len(V)
at=lambda w,after=0:next(x['s'] for x in W if re.sub(r"[^a-z']",'',x['w'].lower())==w and x['s']>=after-.01)
def env(n,a,d):t=np.arange(n)/SR;return np.minimum(t/a,1)*np.exp(-t/d)*np.minimum((n-np.arange(n))/(.012*SR),1)
def tone(f,d,dec,a=.003,h=(1,)):n=int(d*SR);t=np.arange(n)/SR;return sum(g*np.sin(2*np.pi*f*r*t) for r,g in (h if isinstance(h[0],tuple) else [(i+1,g) for i,g in enumerate(h)]))*env(n,a,dec)
def glide(f0,f1,d,dec=9,a=.004,h=(1,)):n=int(d*SR);t=np.arange(n)/SR;ph=2*np.pi*f0*d/np.log(f1/f0)*((f1/f0)**(t/d)-1);return sum(g*np.sin((k+1)*ph) for k,g in enumerate(h))*env(n,a,dec)
def seq(p):
    x=np.zeros(max(int(t*SR)+len(y) for t,y in p))
    for t,y in p:o=int(t*SR);x[o:o+len(y)]+=y
    return x
BAR=[(1,1),(2.756,.35),(5.404,.12)]
def riser(f0,f1,d=.24):n=int(d*SR);return glide(f0,f1,d,h=(1,.18))/np.maximum(env(n,.004,9),1e-6)*np.sin(np.pi*np.arange(n)/n)**2
S=dict(hook=seq([(0,tone(98,.30,.07,.002,(1,.5,.2))),(0,.6*tone(784,.36,.10,.002,BAR)),(.05,.45*glide(440,880,.28,.16))]),
 cut_up=riser(196,392),cut_dn=riser(392,196),cut_low=riser(110,165,.28),
 press=seq([(0,tone(262,.07,.018,.001,(1,.5,.3))),(.055,.6*tone(392,.09,.022,.001,(1,.4)))]),light_die=glide(660,330,.22,.12,h=(1,.2)),
 rewind=seq([(k*.07,tone(f,.12,.05,.003,(1,.25))) for k,f in enumerate((880,740,659,554,494,440))]),swipe=glide(294,523,.18,.08,.03,(1,.1)),
 pick=tone(330,.09,.025,.002,(1,.3)),bite=seq([(k*.045,tone(f,.05,.012,.001,(1,.6,.3))) for k,f in enumerate((410,350,300))]),chair=glide(150,104,.24,.10,.02,(1,.45,.2)),
 thud=tone(123,.22,.055,.001,(1,.6,.3)),pop=glide(330,820,.08,.03,.002),lamp=tone(523,.10,.03,.001,(1,.3)),growl=glide(82,65,.45,.22,.06,(1,.7,.45,.25)),
 coin=seq([(0,tone(988,.10,.06)),(.08,tone(1319,.32,.11))]),bonk=tone(247,.20,.05,.002,(1,.6,.3)),step=tone(147,.12,.030,.001,(1,.4)),
 tag=seq([(0,tone(1175,.10,.04,.002,BAR)),(.07,.7*tone(1397,.14,.05,.002,BAR))]),hum=glide(392,349,.26,.14,.02,(1,.15)),bubble=glide(420,980,.05,.018,.001),
 bell=seq([(0,tone(1047,.35,.12,.002,BAR)),(.10,.7*tone(1319,.35,.13,.002,BAR))]),bump=tone(110,.20,.05,.001,(1,.6,.35)),
 spill=seq([(k*.065,glide(f,f*1.6,.06,.03)) for k,f in enumerate((520,430,560,390,470,350))]),flick=seq([(k*.09,tone(700,.04,.012,.001,(1,.2))) for k in range(3)]),
 laugh=seq([(k*.13,tone(f,.14,.05,.004,(1,.2))) for k,f in enumerate((523,659,587,698))]),drain=glide(523,262,.42,.22,.02,(1,.15)),
 resolve=seq([(0,tone(523.3,.5,.2,.01,(1,.2))),(.12,tone(659.3,.5,.22,.01,(1,.2))),(.24,tone(784,.55,.25,.01,(1,.2)))]),clink=seq([(0,tone(1319,.22,.07,.001,BAR)),(.09,.7*tone(1568,.24,.08,.001,BAR))]),tap=tone(294,.10,.025,.001,(1,.4)))
LP=butter(4,6500,'low',fs=SR,output='sos')
for k,x in S.items():
    x=sosfiltfilt(LP,np.pad(x,(0,960)));S[k]=x/np.abs(x).max()*.5;sf.write(SFX/f'{k}.flac',S[k],SR,subtype='PCM_24')
hit=at('button',16.7);bt=at('bite',20)
C=[(0,'hook',-7,.08),(at('only',2),'light_die',-14,-.12),(3.50,'cut_up',-20,-.14),(4.11,'press',-14,.12),(at('rewinds')-.05,'rewind',-15,-.14),(6.00,'cut_dn',-21,.14),(6.55,'swipe',-20,.12),(8.23,'cut_up',-21,-.12),(at('burned'),'swipe',-17,.16),(11.17,'cut_dn',-21,.12),(at('leans'),'chair',-15,-.12),(at('sandwich',13.8)-.05,'pick',-15,.16),(at('think'),'bite',-15,.12),
 (at('elbow'),'chair',-15,-.14),(hit,'press',-9,.10),(hit,'thud',-12,-.08),(hit+.16,'light_die',-13,-.12),(at('backward'),'rewind',-14,-.14),(bt,'pop',-12,.14),(21.40,'cut_low',-19,-.12),(at('light',22),'lamp',-17,.14),(at('dragon'),'growl',-16,-.10),(at('coin'),'coin',-15,.15),(25.67,'cut_low',-20,.12),(at('helmet')+.10,'bonk',-11,-.10),(27.90,'cut_up',-21,-.14),(at('stairs'),'step',-14,.14),
 (at('dog'),'tag',-18,-.16),(at('hello'),'hum',-17,-.14),(31.87,'cut_dn',-21,.12),(at('nothing',33.4),'bubble',-15,.12),(35.0,'bell',-20,.18),(at('into'),'bump',-10,.10),(at('coffee',37)-.02,'spill',-13,.14),(39.07,'cut_low',-20,-.12),(at('button',40),'flick',-16,.10),(at('laughing'),'laugh',-20,.18),(43.95,'cut_low',-20,-.14),(at('erase'),'swipe',-19,.12),(at('laugh',46.5),'drain',-17,.14),(47.73,'cut_up',-20,-.12),(at('go'),'resolve',-15,-.08),
 (49.0,'cut_dn',-21,.12),(at('mugs'),'clink',-18,.16),(53.70,'cut_up',-21,-.12),(at('fell',56),'tap',-13,.14)]
C.sort();t=np.arange(N)/SR;amb=np.zeros((N,2))
# harmonic hum: L/R share pitch, tiny slow level drift only
for f,g,ph in ((55,1,0),(82.5,.55,1.1),(110,.60,2.0),(137.5,.22,.4),(165,.28,2.7)):
    s=g*np.sin(2*np.pi*f*t+ph)*(1+.10*np.sin(2*np.pi*t/(7.3+f/40)+ph));amb+=s[:,None]*[1+.05*np.cos(ph),1-.05*np.cos(ph)]
amb=sosfiltfilt(butter(4,320,'low',fs=SR,output='sos'),amb,axis=0);amb*=10**(-46/20)/np.sqrt((amb**2).mean())
dip=np.ones(N)
for r in (at('only',2),hit,at('coin'),at('into'),at('laughing'),at('go')):dip*=1-.65*np.exp(-.5*((t-(r-.12))/.13)**2)
amb*=dip[:,None]*np.minimum(1,t/.08)[:,None]*np.minimum(1,(t[-1]-t)/.08)[:,None]
sfxb=np.zeros((N,2))
for s,k,g,p in C:
    x=S[k]/.5*10**(g/20);o=round(s*SR);x=x[:N-o];sfxb[o:o+len(x)]+=x[:,None]*np.sqrt([1-p,1+p])
fdB=lambda v:20*np.log10(v+1e-12);act=np.sqrt((V.mean(1)[np.abs(V.mean(1))>.01]**2).mean());raw=Path('/tmp/undo10_v2.wav');sf.write(raw,V+amb+sfxb,SR,subtype='FLOAT')
def ln(src,x=''):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(src),'-af',f'loudnorm=I=-15.0:TP=-1.2:LRA=9{x}:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;return json.loads(r[r.rindex('{'):r.rindex('}')+1])
m=ln(raw);gain=-15-float(m['input_i']);lim=min(1,10**((-1.7-gain)/20));src=Path('/tmp/undo10_v2l.wav')
subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-af',f'aresample=192000,alimiter=limit={lim:.5f}:attack=2:release=40:level=false:latency=true,aresample={SR}','-c:a','pcm_f32le',str(src)],check=True)
m=ln(src);par=f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true";chk=ln(src,par);out=P/'audio/mix.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-af',f'loudnorm=I=-15.0:TP=-1.2:LRA=9{par},aresample={SR}','-t',f'{N/SR:.6f}','-ar',str(SR),'-c:a','pcm_s24le',str(out)],check=True)
f=ln(out);y,_=sf.read(out);hp=sosfiltfilt(butter(8,2000,'high',fs=SR,output='sos'),y.mean(1));mono=y.mean(1);vm=V.mean(1);busy=np.zeros(N,bool)
for s,k,g,p in C:busy[round(s*SR):round(s*SR)+len(S[k])+int(.03*SR)]=1
for w in W:busy[max(0,int((w['s']-.05)*SR)):int((w['e']+.05)*SR)]=1
q=~busy;vh=sosfiltfilt(butter(8,2000,'high',fs=SR,output='sos'),vm);nov=np.zeros(N,bool)
rms=lambda x:fdB(np.sqrt((x**2).mean()))
print('norm',chk['normalization_type'],'LUFS',f['input_i'],'TP',f['input_tp'],'LRA',f['input_lra'],'gain',round(gain,2),'cues',len(C),'dur',len(y)/SR)
print('pause sec',round(q.sum()/SR,2),'pause full',round(rms(mono[q]),1),'pause>2k mix',round(rms(hp[q]),1),'voice.wav>2k',round(rms(vh[q]),1),'amb rms in mix',round(rms(amb.mean(1))+gain,1),'corr',round(np.corrcoef(y.T)[0,1],3))
print('max gap',max(b[0]-a[0] for a,b in zip(C,C[1:])));print('\n'.join(f'{s:.2f}|{k}|{g}|{p:+.2f}' for s,k,g,p in C))
json.dump(dict(ambience='tonal hum 55-165 Hz',cues=[dict(t=round(s,3),frame=round(s*30),cue=k,gain_db=g,pan=p) for s,k,g,p in C]),open(P/'audio/mix_plan_v2.json','w'),indent=1)
