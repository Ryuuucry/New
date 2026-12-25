from PIL import Image,ImageDraw,ImageFont
import glob,os
os.makedirs('/tmp/undo_blend/img',exist_ok=True); f=[x for x in glob.glob('/usr/share/fonts/truetype/**/*.ttf',recursive=True)]; B=next((x for x in f if 'Sans-Bold.' in x or 'Sans-Bold' in x),f[0]); print(B)
F=lambda n:ImageFont.truetype(B,n)
im=Image.new('RGB',(1024,1200),'#f7f1e2'); d=ImageDraw.Draw(im); d.rectangle((0,0,1024,190),fill='#b8402f'); d.text((512,95),'DECEMBER',font=F(110),fill='#fff6e6',anchor='mm')
for r in range(5):
    for c in range(5):
        x,y=32+c*192,215+r*192; d.rectangle((x,y,x+184,y+184),outline='#4a4038',width=5); d.text((x+92,y+96),'NOTHING',font=F(34),fill='#2b2620',anchor='mm')
im.save('/tmp/undo_blend/img/calendar_basecolor.png')
im=Image.new('RGB',(160,640),'#4d5f52'); d=ImageDraw.Draw(im); d.rectangle((0,60,160,72),fill='#a8976a'); d.rectangle((0,560,160,572),fill='#a8976a')
t=Image.new('RGB',(400,110),'#4d5f52'); ImageDraw.Draw(t).text((200,55),'Drayn',font=F(84),fill='#93926f',anchor='mm'); im.paste(t.rotate(90,expand=True),(25,120)); im.save('/tmp/undo_blend/img/creditbook_basecolor.png')
