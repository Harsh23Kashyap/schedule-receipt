"""Exercise conservative selection boundaries and held-out noninterference."""
import copy
from check_results import choose
candidates=[{'id':'native','valid':True,'search_rank':0},{'id':'challenger','valid':True,'search_rank':1},{'id':'baseline','valid':True,'search_rank':2}]
def fixture(values):
 return [{'phase':'validation','candidate':key,'round':r,'times':[value]*5} for key,rounds in values.items() for r,value in enumerate(rounds)]
rows=fixture({'native':[100,100,100],'challenger':[94,94,110],'baseline':[120,120,120]})
assert choose(candidates,rows,'native')['gate']=='challenger'
rows=fixture({'native':[100,100,100],'challenger':[96,96,96],'baseline':[120,120,120]})
assert choose(candidates,rows,'native')['gate']=='native'
rows=fixture({'native':[100,100,100],'challenger':[95,95,95],'baseline':[120,120,120]})
assert choose(candidates,rows,'native')['gate']=='challenger'
original=choose(candidates,rows,'native')
assert choose(candidates,rows+[{'phase':'heldout','candidate':'native','times':[1e99]}],'native')==original
invalid=copy.deepcopy(candidates);invalid[0]['valid']=False
try:choose(invalid,rows,'native')
except AssertionError:pass
else:raise AssertionError('Incorrect native winner should withhold primary')
print('Threshold, two-round win, retained-native and held-out noninterference checks passed')
