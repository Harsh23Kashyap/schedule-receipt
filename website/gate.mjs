export function median(values) {
  const sorted=[...values].sort((a,b)=>a-b);
  const middle=Math.floor(sorted.length/2);
  return sorted.length%2?sorted[middle]:(sorted[middle-1]+sorted[middle])/2;
}
export function reviewReceipt(text) {
  if(typeof text!=='string'||new TextEncoder().encode(text).length>2*1024*1024) throw new Error('Use a JSON record no larger than 2 MiB.');
  let value;try{value=JSON.parse(text);}catch{throw new Error('The input is not valid JSON.');}
  if(!value||!Array.isArray(value.candidates)||value.candidates.length<1||value.candidates.length>32)throw new Error('Provide 1 to 32 candidates.');
  const ids=new Set();
  const candidates=value.candidates.map((candidate,index)=>{
    if(typeof candidate.id!=='string'||!candidate.id.trim()||candidate.id.length>120||ids.has(candidate.id))throw new Error('Candidate names must be unique, nonempty and at most 120 characters.');
    ids.add(candidate.id);
    if(typeof candidate.correct!=='boolean')throw new Error(`Declare a correctness flag for ${candidate.id}. This tool does not establish it.`);
    if(!Array.isArray(candidate.rounds)||candidate.rounds.length!==3)throw new Error(`${candidate.id} needs exactly three validation rounds.`);
    for(const round of candidate.rounds)if(!Array.isArray(round)||!round.length||round.length>1000||!round.every(t=>typeof t==='number'&&Number.isFinite(t)&&t>0))throw new Error(`${candidate.id} needs finite positive timing values.`);
    return {...candidate,index,roundMedians:candidate.rounds.map(median),mean:candidate.rounds.flat().reduce((a,b)=>a+b,0)/candidate.rounds.flat().length,score:median(candidate.rounds.map(median))};
  });
  const native=candidates.find(candidate=>candidate.id===value.native);
  if(!native||!native.correct)throw new Error('The native candidate must exist and have a declared passing correctness flag.');
  const valid=candidates.filter(candidate=>candidate.correct);
  const challenger=[...valid].sort((a,b)=>a.score-b.score||a.index-b.index)[0];
  const mean=[...valid].sort((a,b)=>a.mean-b.mean||a.index-b.index)[0];
  const wins=challenger.roundMedians.filter((v,i)=>v<native.roundMedians[i]).length;
  const switched=challenger.id!==native.id&&challenger.score<=.95*native.score&&wins>=2;
  return {native:native.id,challenger:challenger.id,gate:switched?challenger.id:native.id,mean:mean.id,switched,challengerRoundWins:wins,challengerNativeRatio:challenger.score/native.score,candidates,scope:'Timing gate only; correctness flags are supplied, no compiler or held-out run is performed.'};
}
