from engine import *
import threading,queue,sys,webbrowser
def run(src,dest,report=print,size=1000):
 src=Path(src).resolve()
 ff=next((str(p) for p in [home/'ffmpeg.exe'] if p.exists()),None) or shutil.which('ffmpeg')
 if not ff:raise RuntimeError('请把 ffmpeg.exe 放在工具目录')
 if not src.is_file():raise ValueError('请选择视频文件')
 name=src.stem[:48]+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')
 template=(home/'viewer.htm').read_text(encoding='utf8')
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=dest) as tmp:
  out=Path(tmp);pages=[];pics=[];rows=[];times=queue.Queue();errors=[]
  cmd=[ff,'-nostdin','-hide_banner','-nostats','-xerror','-i',str(src),'-map','0:V:0','-vf',"setpts=PTS-STARTPTS,scale=320:320:force_original_aspect_ratio=decrease,showinfo",'-fps_mode','passthrough','-q:v','2','-threads','1','-f','image2pipe','-c:v','mjpeg','-']
  proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
  def read():
   for line in proc.stderr:
    m=re.search(rb'pts_time:\s*([0-9.eE+-]+)',line)
    if m:times.put(float(m[1]))
    elif b'showinfo' not in line:errors[:]=(errors+[line.decode('utf8','replace')])[-5:]
   times.put(None)
  thread=threading.Thread(target=read,daemon=True);thread.start()
  def save():
   part=len(pages)+1;start=rows[0][1]+1
   scores=analyze(pics,report,part)
   report(f'第 {part} 卷正在生成四档分组')
   sets=group(scores,rows,start,part,out)
   title=f'第 {part} 卷　{start}–{rows[-1][1]+1} 帧'
   page=template.replace('FIRSTNUM',str(start)).replace('LASTNUM',str(rows[-1][1]+1)).replace('VIDEOINFO',html.escape(src.name)+'　'+title)
   file=f'{part:03}_查看.html'
   (out/file).write_text(page.replace('DATAHERE',json.dumps([rows,sets,pics],ensure_ascii=False)),encoding='utf8')
   pages.append(f'<p><a href="{file}">{title}　›</a>　90% 折叠后 {len(sets[90])} 张</p>')
   pics.clear();rows.clear()
  try:
   buf=b'';n=0
   while chunk:=proc.stdout.read(65536):
    buf+=chunk
    while (end:=buf.find(b'\xff\xd9'))!=-1:
     frame,buf=buf[:end+2],buf[end+2:]
     t=times.get(timeout=30)
     if t is None:raise ValueError('时间戳缺失')
     ms=round(t*1000);stamp=f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'
     n+=1;rows.append([f'{n:04}',n-1,stamp,'','']);pics.append(base64.b64encode(frame).decode())
     if n%100==0:report(f'已读取 {n} 帧')
     if len(rows)==size:save()
   proc.wait();thread.join()
   if proc.returncode or buf or not n or times.get() is not None:raise ValueError('视频读取失败或帧数异常\n'+''.join(errors))
   if rows:save()
  finally:
   if proc.poll() is None:proc.kill();proc.wait()
   thread.join()
  (out/'查看结果.html').write_text('<meta charset=utf-8><title>视频分组</title><style>body{background:#141722;color:white;font:18px system-ui;margin:6%}a{color:#88edd5}</style><h2>'+html.escape(src.name)+f'</h2>共 {n} 帧 · 每卷独立比对 · 每卷附四档 CSV 清单'+''.join(pages),encoding='utf8')
  target=dest/name;out.rename(target)
 return target/('001_查看.html' if len(pages)==1 else '查看结果.html')

def gui():
 import tkinter as tk
 from tkinter import ttk,filedialog,messagebox
 root=tk.Tk();root.title('相似帧筛选器  ·  本地版');root.geometry('680x355')
 src=tk.StringVar(value=sys.argv[1] if len(sys.argv)>1 else '');dest=tk.StringVar(value=str(home.parent/'相似帧分析结果'))
 status=tk.StringVar(value='选择视频或把文件拖到启动脚本上。原视频保持不变。')
 f=ttk.Frame(root,padding=24);f.pack(fill='both',expand=True);f.columnconfigure(0,weight=1)
 ttk.Label(f,text='相似帧筛选器',font=('Microsoft YaHei',17,'bold')).grid(sticky='w')
 def choose(var,fn):
  path=fn()
  if path:var.set(path)
 for i,(v,label,fn) in enumerate([(src,'选择视频',filedialog.askopenfilename),(dest,'输出目录',filedialog.askdirectory)],1):
  ttk.Entry(f,textvariable=v).grid(row=i,column=0,sticky='ew',pady=9)
  ttk.Button(f,text=label,command=lambda v=v,fn=fn:choose(v,fn)).grid(row=i,column=1,padx=6)
 ttk.Label(f,text='每 1,000 帧独立分组　·　输出离线查看器和 90%、95%、98%、99% 四档清单').grid(columnspan=2,sticky='w')
 q=queue.Queue();bar=ttk.Progressbar(f,mode='indeterminate');bar.grid(sticky='ew',pady=12,columnspan=2)
 ttk.Label(f,textvariable=status,wraplength=590).grid(sticky='w',columnspan=2)
 def start():
  a,b=src.get().strip('"'),dest.get()
  if not a or not b:return messagebox.showwarning('路径','请选择视频和输出目录')
  btn.state(['disabled']);bar.start();status.set('正在解码…')
  def work():
   try:q.put(('done',run(a,b,lambda s:q.put(('progress',s)))))
   except Exception as e:q.put(('error',str(e)))
  threading.Thread(target=work).start()
 def poll():
  while not q.empty():
   k,v=q.get()
   if k=='progress':status.set(v);continue
   bar.stop();btn.state(['!disabled'])
   if k=='error':status.set('未完成');messagebox.showerror('分析失败',v)
   else:
    status.set('已保存到 '+str(v.parent));webbrowser.open(v.as_uri());folder.configure(command=lambda p=v.parent:os.startfile(p));folder.state(['!disabled'])
  root.after(120,poll)
 btn=ttk.Button(f,text='开始分析',command=start);btn.grid(row=6,column=0,sticky='ew',pady=10)
 folder=ttk.Button(f,text='打开结果',state='disabled');folder.grid(row=6,column=1)
 root.protocol('WM_DELETE_WINDOW',lambda:messagebox.showinfo('分析中','请等待当前视频完成') if btn.instate(['disabled']) else root.destroy())
 poll();root.mainloop()
if __name__=='__main__':gui()

