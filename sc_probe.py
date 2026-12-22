#!/usr/bin/env python3
import os, json, time, base64, urllib.request, urllib.error
OUT='/tmp/scout'; os.makedirs(OUT, exist_ok=True)
LOG=open(OUT+'/log.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
def post(url, data, timeout=40):
    req=urllib.request.Request(url, data=json.dumps(data).encode(), headers={'content-type':'application/json','User-Agent':'curl/8'}, method='POST')
    try:
        r=urllib.request.urlopen(req, timeout=timeout); return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return {'error':str(e)+' '+e.read()[:120].decode('utf8','replace')}
        except Exception: return {'error':str(e)}
    except Exception as e: return {'error':repr(e)[:200]}
RPCS=['https://api.mainnet-beta.solana.com','https://solana-rpc.publicnode.com','https://solana.drpc.org']
_ri=[0]
def R(method, params, tries=12):
    last=None
    for t in range(tries):
        u=RPCS[(_ri[0]+t)%len(RPCS)]
        r=post(u, {'jsonrpc':'2.0','id':1,'method':method,'params':params})
        if 'result' in r:
            _ri[0]=(_ri[0]+t+1)%len(RPCS); time.sleep(0.9); return r
        last=r; time.sleep(1.4)
    P('FAILED', method, str(last)[:160]); return last
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:160])
O1='E22Z2nKBdA3RpJhM8G2mB35zFA95Qdbs3WGbMNxFhmuH'; O2='H84M3es89eLfGRDhUFxo7xgTQmhzAx4h2oBexU7WNiGN'; PYTH='Dpw1EAVrSB1ibxiDQyTAW6Zip3J4Btk2x4SgApQCeFbX'
MGR='dmgrEuRb9xTckiafn3wpNHNhKq1uqRwPunnZEGCLP1N'
for nm,pk in [('oracle_stable',O1),('oracle_nft',O2),('oracle_pyth',PYTH)]:
    dump('acct_'+nm, R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
    dump('acct_'+nm+'_b64', R('getAccountInfo',[pk,{'encoding':'base64'}]))
    dump('sigs_'+nm, R('getSignaturesForAddress',[pk,{'limit':12}]))
dump('acct_manager2', R('getAccountInfo',[MGR,{'encoding':'jsonParsed'}]))
dump('sigs_manager2', R('getSignaturesForAddress',[MGR,{'limit':12}]))
try:
    sb=json.loads(open('/tmp/scout/scout_prev_borrower_sigs.json').read())
except Exception:
    sb=[]
for i,s in enumerate(sb[:3]):
    dump('bortx_%d'%i, R('getTransaction',[s['signature'],{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
