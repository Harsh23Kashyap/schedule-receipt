"""Independent saved-record correctness, ranking, gate and uncertainty checker."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics as st
import numpy as np

ROOT=Path(__file__).resolve().parent


def choose(candidates,measurements,native):
    valid=[x for x in candidates if x['valid']]
    assert native in [x['id'] for x in valid],'Native winner failed correctness; primary unavailable'
    values={x['id']:[] for x in valid}
    for row in measurements:
        if row['phase']=='validation':values[row['candidate']].append(row)
    means={key:st.mean(t for row in rows for t in row['times']) for key,rows in values.items()}
    medians={key:st.median(st.median(row['times']) for row in rows) for key,rows in values.items()}
    ranks={x['id']:x['search_rank'] for x in valid}
    mean=min(means,key=lambda key:(means[key],ranks[key]));challenger=min(medians,key=lambda key:(medians[key],ranks[key]))
    round_value=lambda key,r:st.median(next(row['times'] for row in values[key] if row['round']==r))
    wins=sum(round_value(challenger,r)<round_value(native,r) for r in range(3))
    accepted=challenger!=native and medians[challenger]<=.95*medians[native] and wins>=2
    return {'native':native,'mean':mean,'gate':challenger if accepted else native,'challenger':challenger,'validation_mean':means,'validation_median':medians,'challenger_round_wins':wins,'switched':accepted}


def inspect_task(folder,task):
    complete=json.loads((folder/'complete.json').read_text());assert complete['task']==task and complete['complete'] and complete['llm_calls']==0
    records=json.loads((folder/'search-records.json').read_text());candidates=json.loads((folder/'candidates.json').read_text());measurements=json.loads((folder/'measurements.json').read_text())
    valid=[]
    for i,record in enumerate(records):
        assert record['index']==i
        text=json.dumps(record['trace'],sort_keys=True,separators=(',',':'))
        assert hashlib.sha256(text.encode()).hexdigest()==record['trace_sha256']
        times=record['search_times'];is_valid=bool(times) and all(math.isfinite(t) and t>0 for t in times)
        assert is_valid==record['search_valid']
        if is_valid:valid.append(record)
    sorted_records=sorted(valid,key=lambda x:(st.mean(x['search_times']),x['index']))
    shortlist=[];seen=set()
    for row in sorted_records:
        if row['trace_sha256'] not in seen:
            shortlist.append(row['index']);seen.add(row['trace_sha256'])
        if len(shortlist)==3:break
    assert [x['record_index'] for x in candidates]==shortlist+[None]
    assert complete['native']==f'record-{shortlist[0]}' and complete['candidate_count']==len(candidates) and complete['search_records']==len(records)
    m,k,n=task['shape']
    for input_index in range(3):
        saved=np.load(folder/f'input-{input_index}.npz');rng=np.random.default_rng(100000+task['index']*10+input_index)
        a=rng.normal(size=(m,k)).astype('float32');b=rng.normal(size=(k,n)).astype('float32');expected=(a.astype('float64')@b.astype('float64')).astype('float32')
        assert np.array_equal(a,saved['a']) and np.array_equal(b,saved['b']) and np.array_equal(expected,saved['expected'])
        for candidate in candidates:
            if candidate['error'] is not None:continue
            actual=np.load(folder/f"{candidate['id']}-output-{input_index}.npy")
            assert actual.shape==(m,n)
            difference=np.abs(actual.astype('float64')-expected.astype('float64'))
            row=candidate['correctness'][input_index]
            assert row['input']==input_index and row['passed']==bool(np.isfinite(actual).all() and np.allclose(actual,expected,rtol=1e-4,atol=1e-4))
            assert math.isclose(row['max_absolute_error'],float(difference.max()),abs_tol=1e-15)
            assert math.isclose(row['max_relative_error'],float((difference/np.maximum(np.abs(expected),1e-30)).max()),rel_tol=1e-12,abs_tol=1e-15)
    for candidate in candidates:
        assert candidate['valid']==(candidate['error'] is None and len(candidate['correctness'])==3 and all(x['passed'] for x in candidate['correctness']))
    ids=[x['id'] for x in candidates if x['valid']]
    assert len(measurements)==12*len(ids)
    expected_keys=[]
    for phase,rounds,offset in [('validation',3,0),('heldout',9,3)]:
        for r in range(rounds):
            shift=(task['index']+r+offset)%len(ids);order=ids[shift:]+ids[:shift]
            expected_keys.extend((phase,r,pos,key) for pos,key in enumerate(order))
    assert [(x['phase'],x['round'],x['position'],x['candidate']) for x in measurements]==expected_keys
    assert all(len(x['times'])==5 and all(math.isfinite(t) and t>0 for t in x['times']) for x in measurements)
    decision=choose(candidates,measurements,complete['native'])
    heldout={key:st.median(st.median(row['times']) for row in measurements if row['phase']=='heldout' and row['candidate']==key) for key in ids}
    assert 'baseline' in heldout
    oracle=min(heldout,key=heldout.get)
    return {'task':task,'selection':decision,'heldout_seconds':heldout,'gate_native_ratio':heldout[decision['gate']]/heldout[decision['native']], 'gate_mean_ratio':heldout[decision['gate']]/heldout[decision['mean']], 'baseline_ratios':{policy:heldout[decision[policy]]/heldout['baseline'] for policy in ['native','mean','gate']},'hindsight_oracle':oracle,'oracle_native_ratio':heldout[oracle]/heldout[decision['native']],'measurement_repeat_values':len(measurements)*5,'distinct_search_candidates':len(shortlist),'valid_candidates':len(ids)}


def summarize(rows):
    assert len(rows)==12
    logs=np.array([math.log(row['gate_native_ratio']) for row in rows]).reshape(6,2)
    rng=np.random.default_rng(90222);samples=rng.integers(0,6,size=(10000,6));boot=np.exp(logs[samples].mean(axis=(1,2)))
    return {'tasks':12,'shapes':6,'gate_native_geometric_ratio':float(np.exp(logs.mean())),'shape_bootstrap_95':np.quantile(boot,[.025,.975]).tolist(),'gate_mean_geometric_ratio':math.exp(st.mean(math.log(row['gate_mean_ratio']) for row in rows)),'switches':sum(row['selection']['switched'] for row in rows),'gate_regressions_over_5pct':sum(row['gate_native_ratio']>1.05 for row in rows),'gate_improvements_over_5pct':sum(row['gate_native_ratio']<.95 for row in rows),'scope':'Descriptive six-shape, two-seed CPU study; not model routing, GPU or general performance gain.'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('collection',choices=['first','fresh']);args=parser.parse_args()
    cohort=json.loads((ROOT/'cohort.json').read_text());rows=[];errors=[]
    for task in cohort:
        try:rows.append(inspect_task(ROOT/'results'/args.collection/task['id'],task))
        except Exception as exc:errors.append({'task':task['id'],'error':repr(exc)})
    report={'collection':args.collection,'complete':not errors and len(rows)==12,'errors':errors,'rows':rows,'primary':summarize(rows) if not errors and len(rows)==12 else None}
    (ROOT/'results'/args.collection/'CHECKED.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'complete':report['complete'],'errors':errors,'primary':report['primary']}))
    if not report['complete']:raise SystemExit(1)


if __name__=='__main__':main()
