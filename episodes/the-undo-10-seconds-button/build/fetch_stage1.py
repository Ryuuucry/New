import re,html,urllib.request,os,sys
from concurrent.futures import ThreadPoolExecutor as T
out=sys.argv[1]
def get(u): return urllib.request.urlopen(u,timeout=60).read()
files=[]
def walk(i,d):
    t=get('https://drive.google.com/embeddedfolderview?id='+i).decode('utf8','replace')
    for u,n in re.findall(r'href="([^"]+)" target="_blank".*?flip-entry-title">(.*?)<',t,re.S):
        n=html.unescape(n); assert '/' not in n and n not in('.','..')
        m=re.search(r'folders/([\w-]+)',u); f=re.search(r'file/d/([\w-]+)',u)
        if m: walk(m[1],os.path.join(d,n))
        elif f and not n.endswith('_fit.wav'): files.append((f[1],os.path.join(d,n)))
walk('1-3EtZkHWL6RF61dZhpRDXnzsUXxEWZPG',out)
def one(a):
    b=get(f'https://drive.usercontent.google.com/download?id={a[0]}&export=download&confirm=t')
    if b[:15].lower().startswith(b'<!doctype html') and not a[1].endswith('.html'): return 'HTML '+a[1]
    os.makedirs(os.path.dirname(a[1]),exist_ok=True); open(a[1],'wb').write(b)
print([r for r in T(12).map(one,files) if r],len(files))
