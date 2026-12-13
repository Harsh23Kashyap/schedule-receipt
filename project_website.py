"""Project only complete checked native collections into source-bound receipts."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 for name,value in json.loads((ROOT/'FREEZE.json').read_text())['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==value,name
 for name,value in json.loads((ROOT/'qa/first-scientific-seal.json').read_text()).items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==value,name
 data={'scope':'Native CPU schedule review, no language-model calls or full MOSAIC reproduction.','collections':{}}
 for collection in ['first','fresh']:
  report=json.loads((ROOT/'results'/collection/'CHECKED.json').read_text());assert report['complete'] and len(report['rows'])==12
  cells=[]
  for row in report['rows']:
   folder=ROOT/'results'/collection/row['task']['id'];names=['candidates.json','measurements.json','search-records.json','complete.json']
   sources={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in names}
   candidates=json.loads((folder/'candidates.json').read_text());measurements=json.loads((folder/'measurements.json').read_text())
   cells.append({'checked':row,'candidates':candidates,'measurements':measurements,'source_sha256':sources})
  data['collections'][collection]={'primary':report['primary'],'cells':cells}
 (ROOT/'website/study.json').write_text(json.dumps(data,indent=2)+'\n')
 print('24 checked native receipts projected; no held-out data used for policy choice')

if __name__=='__main__':main()
