import sys,glob
from PIL import Image,ImageDraw
d,out,cols=sys.argv[1],sys.argv[2],int(sys.argv[3]); fs=sorted(glob.glob(d+'/*.jpg')); fs=fs[int(sys.argv[4]):int(sys.argv[5])] if len(sys.argv)>5 else fs
w,h=Image.open(fs[0]).size; r=(len(fs)+cols-1)//cols; S=Image.new('RGB',(w*cols,h*r))
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGB'); g=im.convert("L"); l=sum(g.tobytes())/(w*h); dr=ImageDraw.Draw(im); dr.text((5,5),f"{f[-9:-4]} L{l:.0f}",fill='red'); dr.line((0,int(h*.7),w,int(h*.7)),fill='red'); S.paste(im,((i%cols)*w,(i//cols)*h))
S.save(out,quality=82); print(S.size)
