"""Collect every registered task serially before inspecting study outcomes."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 parser=argparse.ArgumentParser();parser.add_argument('collection',choices=['first','fresh']);args=parser.parse_args()
 freeze=json.loads((ROOT/'FREEZE.json').read_text())
 for name,value in freeze['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==value,name
 for name,value in freeze['libraries'].items():assert hashlib.sha256((ROOT/'author-code'/name).read_bytes()).hexdigest()==value,name
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT/'author-code',text=True).strip()==freeze['upstream_head']
 assert not subprocess.check_output(['git','diff','--name-only'],cwd=ROOT/'author-code',text=True).strip()
 out=ROOT/'results'/args.collection;out.mkdir(parents=True,exist_ok=False)
 env=os.environ.copy();env.update({'PYTHONPATH':str(ROOT/'author-code/python'),'TVM_LIBRARY_PATH':str(ROOT/'author-code/build-local'),'TVM_NUM_THREADS':'1','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'1'})
 executions=[]
 for task in json.loads((ROOT/'cohort.json').read_text()):
  started=time.monotonic()
  with (out/f"{task['id']}.log").open('wb') as log:
   try:
    result=subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'collect.py'),args.collection,task['id']],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=900)
    row={'id':task['id'],'exit_code':result.returncode,'timeout':False}
   except subprocess.TimeoutExpired:row={'id':task['id'],'exit_code':None,'timeout':True}
  row['elapsed_seconds']=time.monotonic()-started;executions.append(row)
  (out/'executions.json').write_text(json.dumps(executions,indent=2)+'\n')
  print('Task terminal:',task['id'],flush=True)
 subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'check_results.py'),args.collection],cwd=ROOT,check=True)

if __name__=='__main__':main()
