"""Batch raw audio -> GP5 -> fingering -> print, preserving failed cases for review."""
import argparse,sys,subprocess,json,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parent
def process(path):
 d=args.output/path.stem
 result={'source':path.name,'ok':False}
 try:
  d.mkdir()
  for stage,inputs in [('transcribe',[path,d/'raw']),('fingers',[d/'raw/score.gp5',d/'hand']),('render',[d/'hand/fingered.gp5',d/'print','--title',path.stem])]:
   result['stage']=stage
   with (d/(stage+'.log')).open('wb') as log:
    subprocess.run([sys.executable,root/(stage+'.py'),*inputs],stdout=log,stderr=subprocess.STDOUT,check=True)
  result.update(ok=True,stage='draft')
 except Exception as exc:result['error']=str(exc)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--workers',type=int,default=2)
 args=p.parse_args()
 files=sorted(x for x in args.source.iterdir() if x.suffix.lower() in ('.wav','.mp3','.flac','.m4a'))
 if not files or len({x.stem.lower() for x in files})!=len(files):sys.exit('Provide distinct audio stems')
 args.output.mkdir(parents=True,exist_ok=False)
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:results=list(pool.map(process,files))
 (args.output/'batch.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf8')
 print([(x['source'],x['stage']) for x in results])
 if not all(x['ok'] for x in results):sys.exit(2)
