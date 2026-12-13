"""Check immutable science, all source projections and saved numerical evidence."""
import hashlib,json,math
from pathlib import Path
from check_results import inspect_task,summarize
ROOT=Path(__file__).resolve().parent

def main():
 for manifest in ['FREEZE.json','qa/first-scientific-seal.json','qa/scientific-seal.json']:
  data=json.loads((ROOT/manifest).read_text())
  for name,value in data.get('files',data).items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==value,(manifest,name)
 study=json.loads((ROOT/'website/study.json').read_text());cohort=json.loads((ROOT/'cohort.json').read_text())
 for collection in ['first','fresh']:
  report=json.loads((ROOT/'results'/collection/'CHECKED.json').read_text());assert report['complete'] and not report['errors']
  rows=[inspect_task(ROOT/'results'/collection/task['id'],task) for task in cohort]
  assert rows==report['rows']
  assert report['primary']==study['collections'][collection]['primary']
  recomputed=summarize(rows)
  differences=[]
  def compare(a,b,path='primary'):
   if isinstance(a,dict):
    assert a.keys()==b.keys(),path
    for key in a:compare(a[key],b[key],path+'.'+key)
   elif isinstance(a,list):
    assert len(a)==len(b),path
    for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+f'[{i}]')
   elif isinstance(a,float):
    assert math.isfinite(a) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-15),(path,a,b)
    differences.append(abs(a-b))
   else:assert a==b,(path,a,b)
  compare(recomputed,report['primary'])
  print(collection,'maximum aggregate floating-point recomputation difference',max(differences))
  for row,cell in zip(rows,study['collections'][collection]['cells']):
   assert cell['checked']==row
   folder=ROOT/'results'/collection/row['task']['id']
   assert cell['candidates']==json.loads((folder/'candidates.json').read_text())
   assert cell['measurements']==json.loads((folder/'measurements.json').read_text())
   for name,value in cell['source_sha256'].items():assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==value
 print('All24native task correctness/selection/uncertainty and projections checked; scientific seals unchanged')

if __name__=='__main__':main()
