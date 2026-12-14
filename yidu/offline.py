import sys, re
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent/'offline_lib'))
import sentencepiece as sp
import ctranslate2 as ct
from lingua import LanguageDetectorBuilder,Language

tags=dict(zip('简体中文 繁体中文 英语 日语 韩语 德语 法语 俄语 西班牙语 意大利语 葡萄牙语 波兰语 荷兰语 土耳其语 乌克兰语 越南语 泰语 阿拉伯语 印尼语 瑞典语 捷克语 匈牙利语 芬兰语 丹麦语 挪威语 罗马尼亚语 希腊语 印地语'.split(),
'zho_Hans zho_Hant eng_Latn jpn_Jpan kor_Hang deu_Latn fra_Latn rus_Cyrl spa_Latn ita_Latn por_Latn pol_Latn nld_Latn tur_Latn ukr_Cyrl vie_Latn tha_Thai arb_Arab ind_Latn swe_Latn ces_Latn hun_Latn fin_Latn dan_Latn nob_Latn ron_Latn ell_Grek hin_Deva'.split(),strict=True))
names=dict(zip([getattr(Language,n) for n in 'ENGLISH JAPANESE KOREAN GERMAN FRENCH RUSSIAN SPANISH ITALIAN PORTUGUESE POLISH DUTCH TURKISH UKRAINIAN VIETNAMESE THAI ARABIC INDONESIAN SWEDISH CZECH HUNGARIAN FINNISH DANISH BOKMAL ROMANIAN GREEK HINDI'.split()],list(tags)[2:],strict=True))
@lru_cache(1)
def detector():
 return LanguageDetectorBuilder.from_languages(*names).build()
def detect(s):
 if re.search('[ぁ-ヿ]',s):return '日语'
 if re.search('[가-힣]',s):return '韩语'
 if re.search('[一-鿿]',s):return '繁体中文' if re.search('[這個遊戲過關歡譯體語國與們說開時點擊]',s) else '简体中文'
 if re.search('[а-яА-ЯёЁ]',s):return '乌克兰语' if re.search('[іїєґІЇЄҐ]',s) else '俄语'
 return names.get(detector().detect_language_of(s[:1500]),'英语')
@lru_cache(1)
def engine():
 return sp.SentencePieceProcessor(model_file='model/sentencepiece.bpe.model'),ct.Translator('model',device='cpu',compute_type='int8',intra_threads=4)
def chunks(row,p):
 while row:
  ids=p.encode(row[:800],out_type=str)
  if len(row)<=800 and len(ids)<=300:
   yield ids
   return
  end=min(800,len(row))
  while len(p.encode(row[:end]))>300:end=end*3//4
  cuts=[m.end() for m in re.finditer(r'[。！？.!?；;]|\s',row[:end]) if m.end()>end//2]
  if cuts:end=cuts[-1]
  yield p.encode(row[:end],out_type=str)
  row=row[end:].lstrip()
def translate(text,a,b):
 if a=='自动检测':a=detect(text)
 if a==b:return text,a
 p,t=engine()
 lines=[]
 for row in text.splitlines():
  if not any(x.isalpha() for x in row):
   lines.append(row)
   continue
  if a in ('简体中文','繁体中文','日语'):row=re.sub(r'(?<=[ぁ-ヿ一-鿿]) +(?=[ぁ-ヿ一-鿿])','',row)
  parts=[]
  for tokens in chunks(row,p):
   out=t.translate_batch([[tags[a],*tokens,'</s>']],target_prefix=[[tags[b]]],beam_size=3,max_decoding_length=512,no_repeat_ngram_size=5)[0].hypotheses[0]
   parts.append(p.decode(out[1:]).strip())
  lines.append(('' if b in ('简体中文','繁体中文','日语') else ' ').join(parts))
 return '\n'.join(lines),a
