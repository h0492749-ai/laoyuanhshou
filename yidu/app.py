import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
import re,requests,threading,ctypes as c,tkinter as tk
from ctypes import wintypes as w
from PIL import Image,ImageGrab,ImageDraw,ImageFont,ImageOps
home=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(home,'extra'))
os.chdir(home)
import tesserocr

langs={'自动检测':('eng+chi_sim+jpn+rus+deu+fra+spa+kor','auto')}
for item in '简体中文:chi_sim:zh-CN 繁体中文:chi_tra:zh-TW 英语:eng:en 日语:jpn:ja 韩语:kor:ko 德语:deu:de 法语:fra:fr 俄语:rus:ru 西班牙语:spa:es 意大利语:ita:it 葡萄牙语:por:pt 波兰语:pol:pl 荷兰语:nld:nl 土耳其语:tur:tr 乌克兰语:ukr:uk 越南语:vie:vi 泰语:tha:th 阿拉伯语:ara:ar 印尼语:ind:id 瑞典语:swe:sv 捷克语:ces:cs 匈牙利语:hun:hu 芬兰语:fin:fi 丹麦语:dan:da 挪威语:nor:no 罗马尼亚语:ron:ro 希腊语:ell:el 印地语:hin:hi'.split():
 name,ocr,code=item.split(':')
 langs[name]=(ocr,code)
codes={v[1].lower():k for k,v in langs.items()}
codes.update({'zh':'简体中文','zh-hans':'简体中文','zh-hant':'繁体中文','nb':'挪威语'})
def read(im,lang):
 im=im.convert('L')
 if im.resize((1,1)).getpixel((0,0))<126: im=ImageOps.invert(im)
 im=ImageOps.autocontrast(im)
 scale=3 if im.width<1300 else 2
 im=ImageOps.expand(im.resize((im.width*scale,im.height*scale),Image.Resampling.LANCZOS),20,255)
 with tesserocr.PyTessBaseAPI(path='./data/',lang=langs[lang][0],psm=6) as api:
  api.SetImage(im)
  s=api.GetUTF8Text().strip()
 if not s: raise ValueError('没有识别到文字，请重新框选。')
 return s

def translate(s,lang,target):
 detected=lang
 parts=[]
 for row in s.splitlines():
  if parts and len(parts[-1])+len(row)<450 and not re.search(r'[.!?。？！]$',parts[-1]):
   parts[-1]+= (' ' if not re.search('[ぁ-ヿ一-鿿]',row) else '')+row
  else: parts.extend(row[i:i+450] for i in range(0,len(row),450))
 result=[]
 for part in parts:
  for attempt in range(2):
   try:
    r=requests.get('https://translate.googleapis.com/translate_a/single',params=dict(client='gtx',sl=langs[lang][1],tl=langs[target][1],dt='t',q=part),timeout=(4,7))
    break
   except (requests.Timeout,requests.ConnectionError):
    if attempt: raise
  r.raise_for_status()
  if detected=='自动检测': detected=codes.get(str(r.json()[2]).lower(),detected)
  result.append(''.join(x[0] for x in r.json()[0] if x[0]))
 return '\n'.join(result),detected

if sys.stderr is None: sys.stderr=sys.stdout=open(os.devnull,'w')
u=c.windll.user32
kernel=c.windll.kernel32
u.SetProcessDPIAware()

def select():
 global overlay
 if busy or overlay: return

 root.withdraw()
 top=overlay=tk.Toplevel(root)
 top.overrideredirect(True)
 top.attributes('-topmost',True,'-alpha',0.25)
 x,y,width,height=[u.GetSystemMetrics(i) for i in range(76,80)]
 top.geometry(f'{width}x{height}+0+0')
 cv=tk.Canvas(top,bg='black',cursor='crosshair',highlightthickness=0)
 cv.pack(fill='both',expand=True)
 top.update_idletasks()
 u.SetWindowPos(u.GetParent(top.winfo_id()) or top.winfo_id(),-1,x,y,width,height,0x40)
 top.focus_force()
 start=[]
 def close(e=None):
  global overlay
  top.destroy()
  overlay=None
  if e: root.deiconify()
 def down(e):
  start[:]=[e.x,e.y]
 def move(e):
  if start:
   cv.delete('all')
   cv.create_rectangle(*start,e.x,e.y,outline='cyan',width=4,fill='white')
 def release(e):
  if not start:return
  a,b=sorted((start[0],e.x))
  h,k=sorted((start[1],e.y))
  if b-a<8 or k-h<8: return close(e)
  origin=(cv.winfo_rootx(),cv.winfo_rooty())
  close()
  root.after(140,grab,(origin[0]+a,origin[1]+h,origin[0]+b,origin[1]+k))
 cv.bind('<Button-1>',down)
 cv.bind('<B1-Motion>',move)
 cv.bind('<ButtonRelease-1>',release)

 top.bind('<Button-3>',close)

from tkinter import ttk
root=tk.Tk()
root.title('译读 · 本地互译版')
root.attributes('-topmost',True)
bg='#162331'
root.configure(bg=bg)
font=('Microsoft YaHei UI',10)
root.option_add('*TCombobox*Listbox.font',font)
busy=False
overlay=None
last=None
def row():
 f=tk.Frame(root,bg=bg)
 f.pack(fill='x',padx=14,pady=6)
 return f
buttons=[]
def button(f,title,fn,bright=False):
 b=tk.Button(f,text=title,command=fn,font=font,relief='flat',bg='#1874ae' if bright else '#28445e',fg='white',padx=9,cursor='hand2')
 b.pack(side='left',padx=3)
 buttons.append(b)
 return b
def combo(f,values,i):
 t=ttk.Combobox(f,values=values,font=font,state='readonly',width=11,height=14)
 t.current(i)
 t.pack(side='left',fill='x',expand=True,padx=3)
 return t
def field(color):
 t=tk.Text(root,wrap='char',height=4,font=('Microsoft YaHei UI',11),padx=10,pady=8,bg=color,fg='#f0f6ff',insertbackground='white',relief='flat',width=28,undo=True)
 t.pack(fill='both',expand=True,padx=16,pady=3)
 return t
def put(t,s):
 t.configure(state='normal')
 t.delete('1.0','end')
 t.insert('1.0',s)
 if t==output:t.configure(state='disabled')
def get(t):return t.get('1.0','end-1c').strip()
def paste():
 try: put(source,root.clipboard_get())
 except tk.TclError:status.set('剪贴板里没有文字')
def copy():
 if get(output):
  root.clipboard_clear()
  root.clipboard_append(get(output))
  status.set('已复制译文')
def clear():
 global last
 last=None
 put(source,'')
 put(output,'')
 status.set('上方输入原文，或点击框选')
def swap():
 global last
 a,b=choice.get(),target.get()
 valid=last and last[:3]==(get(source),a,b)
 if a=='自动检测':
  if valid and last[3]!='自动检测': a=last[3]
  elif get(source):
   status.set('请先翻译以检测原文语言，或手动选择源语言')
   return
  else:a='英语' if b!='英语' else '简体中文'
 choice.set(b)
 target.set(a)
 if valid:
  old=get(source)
  put(source,get(output))
  put(output,old)
  last=(get(source),b,a,b)
 else:
  put(output,'')
  last=None
 status.set('已交换语言，点击翻译可重新翻译')
def lock(flag):
 global busy
 busy=flag
 for t in buttons+[source]:t.configure(state='disabled' if flag else 'normal')
 for t in [choice,target,mode]:t.configure(state='disabled' if flag else 'readonly')
def finish(text,a,b,result,detected,err):
 global last
 lock(False)
 if text:put(source,text)
 put(output,result)
 last=None if err else (text,a,b,detected)
 status.set(err or (mode.get()+'  ·  '+detected+'  →  '+b))
def work(im,text,a,b,local):
 result=err=''
 detected=a
 try:
  if im is not None:text=read(im,a)
  if local:
   import offline
   result,detected=offline.translate(text,a,b)
  else:
   result,detected=translate(text,a,b)
  if not result:err='未收到译文，请重试'
 except requests.RequestException:err='翻译服务连接失败，请重试'
 except Exception as e:err=('本地处理失败，未联网。请检查模型或重新框选' if local else '处理失败，请确认源语言或重新框选')
 root.after(0,finish,text,a,b,result,detected,err)
def start(im=None):
 if busy:return
 text=get(source) if im is None else ''
 if not text and im is None:
  status.set('请先输入或粘贴文字')
  return
 if im is not None:put(source,'')
 put(output,'')
 lock(True)
 status.set('正在识别并翻译…' if im is not None else '正在翻译…')
 threading.Thread(target=work,args=(im,text,choice.get(),target.get(),mode.current()==0),daemon=True).start()
def grab(rect):
 try:im=ImageGrab.grab(bbox=rect,all_screens=True)
 except Exception:
  status.set('截图失败，请重新框选')
  return
 finally:root.deiconify()
 start(im)
head=row()
mode=combo(head,['本地离线','Google 在线'],0)
notice=tk.StringVar(value='文字与截图均留在本机')
def on_mode(e):
 notice.set('文字与截图均留在本机' if mode.current()==0 else '将向 Google 发送待翻译文字')
 status.set('已切换至'+mode.get()+'，请点击翻译')
mode.bind('<<ComboboxSelected>>',on_mode)
tk.Label(head,textvariable=notice,bg=bg,fg='#8ed6ff',font=font).pack(side='right',padx=5)
bar=row()
choice=combo(bar,list(langs),0)
button(bar,'⇄ 交换',swap)
target=combo(bar,list(langs)[1:],0)
source=field('#213448')
controls=row()
button(controls,'框选',select,True)
button(controls,'粘贴',paste)
button(controls,'清空',clear)
button(controls,'翻译',start,True)
button(controls,'复制译文',copy)
output=field('#1c3042')
status=tk.StringVar(value='上方输入原文，或点击框选。右键可取消框选')
for opts,color in [({'textvariable':status},'#8ed6ff'),({'text':'本地模型 NLLB-200 · 仅限非商业用途'},'#9db4c8')]:
 tk.Label(root,**opts,bg=bg,fg=color,font=('Microsoft YaHei UI',9),anchor='w').pack(fill='x',padx=16,pady=2)
root.update_idletasks()
root.minsize(max(450,root.winfo_reqwidth()+6),root.winfo_reqheight())
root.mainloop()

