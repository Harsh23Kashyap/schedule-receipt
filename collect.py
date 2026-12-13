"""Prospectively registered native MCTS schedule selection; one task per process."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import socket
import time

ROOT=Path(__file__).resolve().parent


def dump(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('collection',choices=['first','fresh']);parser.add_argument('task_id');args=parser.parse_args()
    task=next(x for x in json.loads((ROOT/'cohort.json').read_text()) if x['id']==args.task_id)
    out=ROOT/'results'/args.collection/task['id'];out.mkdir(parents=True,exist_ok=False)
    connect=socket.socket.connect
    def guarded(connection,address):
        if isinstance(address,tuple) and address[0] not in {'127.0.0.1','::1','localhost'}:raise RuntimeError('Remote connection prohibited')
        return connect(connection,address)
    socket.socket.connect=guarded
    import numpy as np
    import tvm
    from tvm import te,meta_schedule as ms
    from tvm.meta_schedule.search_strategy import mcts_search
    from tvm.meta_schedule.runner import LocalRunner,EvaluatorConfig
    class NoModel:
        def __init__(self,verbose=True):pass
        def pick_mutators(self,**kwargs):raise AssertionError('Unexpected LLM call')
        def course_alteration_mutators(self,**kwargs):raise AssertionError('Unexpected LLM call')
    mcts_search.LLMGuidancePolicy=NoModel
    m,k,n=task['shape'];a=te.placeholder((m,k),name='A');b=te.placeholder((k,n),name='B');r=te.reduce_axis((0,k),name='k')
    c=te.compute((m,n),lambda i,j:te.sum(a[i,r]*b[r,j],axis=r),name='C');function=te.create_prim_func([a,b,c])
    strategy=mcts_search.MCTSSearchPyFull(population_size=3,init_measured_ratio=0,init_min_unmeasured=3,max_fail_count=20,genetic_num_iters=1,genetic_mutate_prob=.85,genetic_max_fail_count=2,mcts_max_depth=3,mcts_num_threads=1,mcts_num_rollouts_per_expansion=1,use_llm=False,verbose=1)
    started=time.monotonic()
    database=ms.tune_tir(mod=function,target='llvm -num-cores=1',work_dir=str(out/'native'),max_trials_global=12,num_trials_per_iter=4,strategy=strategy,num_tuning_cores=1,seed=task['seed'],runner=LocalRunner(evaluator_config=EvaluatorConfig(number=10,repeat=5,min_repeat_ms=0)))
    records=database.get_all_tuning_records();all_records=[]
    for index,record in enumerate(records):
        times=[float(x) for x in record.run_secs] if record.run_secs is not None else []
        trace=record.trace.as_json();serialized=json.dumps(trace,sort_keys=True,separators=(',',':'))
        all_records.append({'index':index,'search_times':times,'trace':trace,'trace_sha256':hashlib.sha256(serialized.encode()).hexdigest(),'search_valid':bool(times) and all(math.isfinite(t) and t>0 for t in times)})
    dump(out/'search-records.json',all_records)
    ranked=sorted((r for r in all_records if r['search_valid']),key=lambda r:(sum(r['search_times'])/len(r['search_times']),r['index']))
    chosen=[];seen=set()
    for record in ranked:
        if record['trace_sha256'] in seen:continue
        seen.add(record['trace_sha256']);chosen.append(record)
        if len(chosen)==3:break
    if not chosen:raise RuntimeError('No valid native search record')
    candidates=[{'id':f"record-{r['index']}",'record_index':r['index'],'search_rank':rank} for rank,r in enumerate(chosen)]+[{'id':'baseline','record_index':None,'search_rank':len(chosen)}]
    compiled={};inputs=[]
    for input_index in range(3):
        rng=np.random.default_rng(100000+task['index']*10+input_index)
        av=rng.normal(size=(m,k)).astype('float32');bv=rng.normal(size=(k,n)).astype('float32');expected=(av.astype('float64')@bv.astype('float64')).astype('float32')
        np.savez(out/f'input-{input_index}.npz',a=av,b=bv,expected=expected)
        inputs.append((av,bv,expected))
    for candidate in candidates:
        candidate['correctness']=[];candidate['error']=None
        try:
            if candidate['record_index'] is None:module=tvm.build(function,target='llvm')
            else:module=tvm.build(records[candidate['record_index']].as_measure_candidate().sch.mod,target='llvm')
            for input_index,(av,bv,expected) in enumerate(inputs):
                output=tvm.nd.empty((m,n),dtype='float32');module(tvm.nd.array(av),tvm.nd.array(bv),output);actual=output.numpy()
                np.save(out/f"{candidate['id']}-output-{input_index}.npy",actual)
                difference=np.abs(actual.astype('float64')-expected.astype('float64'))
                candidate['correctness'].append({'input':input_index,'max_absolute_error':float(difference.max()),'max_relative_error':float((difference/np.maximum(np.abs(expected),1e-30)).max()),'passed':bool(np.isfinite(actual).all() and np.allclose(actual,expected,rtol=1e-4,atol=1e-4))})
            candidate['valid']=all(row['passed'] for row in candidate['correctness'])
            if candidate['valid']:compiled[candidate['id']]=module
        except Exception as exc:
            candidate['valid']=False;candidate['error']=repr(exc)
        dump(out/'candidates.json',candidates)
    timing_args=[tvm.nd.array(inputs[0][0]),tvm.nd.array(inputs[0][1]),tvm.nd.empty((m,n),dtype='float32')]
    measurements=[]
    valid=[candidate['id'] for candidate in candidates if candidate['valid']]
    for phase,rounds,offset in [('validation',3,0),('heldout',9,3)]:
        for round_index in range(rounds):
            shift=(task['index']+round_index+offset)%len(valid)
            order=valid[shift:]+valid[:shift]
            for position,candidate_id in enumerate(order):
                module=compiled[candidate_id]
                times=[float(t) for t in module.time_evaluator(module.entry_name,tvm.cpu(),number=20,repeat=5,min_repeat_ms=0)(*timing_args).results]
                assert len(times)==5 and all(math.isfinite(t) and t>0 for t in times)
                measurements.append({'phase':phase,'round':round_index,'position':position,'candidate':candidate_id,'times':times})
                dump(out/'measurements.json',measurements)
    dump(out/'complete.json',{'task':task,'native':candidates[0]['id'],'candidate_count':len(candidates),'search_records':len(records),'llm_calls':0,'elapsed_seconds':time.monotonic()-started,'complete':True,'scope':'Native CPU schedule validation extension, not full MOSAIC reproduction.'})


if __name__=='__main__':main()
