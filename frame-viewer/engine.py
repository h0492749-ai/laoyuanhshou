from pathlib import Path
import numpy as np,json,base64,io,csv,subprocess,tempfile,re,html,os,shutil
from PIL import Image
from datetime import datetime
home=Path(__file__).resolve().parent
def analyze(pics,report,part):
 N=len(pics)

 x=np.array([np.asarray(Image.open(io.BytesIO(base64.b64decode(p))).resize((320,180)).convert('YCbCr')) for p in pics])
 y=x[:,:,:,0].reshape(N,18,10,32,10).transpose(0,1,3,2,4).reshape(N,576,100).astype('f')
 c=x[:,:,:,1:].reshape(N,18,10,32,10,2).mean((2,4),dtype='f').reshape(N,576,2)
 m=y.mean(2);y-=m[:,:,None];v=y.var(2)
 score=np.eye(N)
 for i in range(1,N):
  if i%50==0: report(f'比对第 {part} 卷　{i} / {N}')
  l=(2*m[:i]*m[i]+6.5025)/(m[:i]**2+m[i]**2+6.5025)
  ids=np.where(l.mean(1)>.89999)[0]
  if not len(ids):continue
  cov=np.einsum('ijk,jk->ij',y[ids],y[i])/100
  color=400/(400+((c[ids]-c[i])**2).sum(2))
  s=(l[ids]*(2*cov+58.5225)/(v[ids]+v[i]+58.5225)*color).mean(1)
  score[i,ids]=score[ids,i]=np.minimum(s,1)

 return score
def group(s,r,start,part,out):
 N=len(r)
 sets={}

 for t in (90,95,98,99):
  g=[[i] for i in range(N)]
  for i,j in sorted(zip(*np.where(np.triu(s>t/100,1))),key=lambda z:-s[z]):
   a,b=g[i],g[j]
   if a is b or s[np.ix_(a,b)].min()<=t/100:continue
   u=sorted(a+b)
   for k in u:g[k]=u
  groups=[a for i,a in enumerate(g) if a[0]==i]
  assert sorted(sum(groups,[]))==list(range(N))
  sets[t]=[]
  records=[]
  for n,a in enumerate(groups,1):
   mat=s[np.ix_(a,a)]
   assert mat.min()>t/100
   rep=a[mat.mean(1).argmax()]
   sets[t].append([a,int(rep),round(mat.min()*100,4)])
   for i in a:records.append(r[i]+[f'G{n:03}',len(a),rep+start,f'{s[i,rep]:.4%}',f'{mat.min():.4%}'])
  # print(t,len(groups),sum(len(a)>1 for a in groups),max(map(len,groups)),[a for a in groups if len(a)>5][:2])
  if True:
   with (out/f'{part:03}_分组_{t}.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['编号','零基帧','时间（时分秒.毫秒）','标记','说明','组号','帧数','代表帧编号','与代表帧相似度','组内最低相似度']);w.writerows(sorted(records,key=lambda z:z[1]))

 return sets
