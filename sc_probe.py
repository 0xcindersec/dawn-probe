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
            _ri[0]=(_ri[0]+t+1)%len(RPCS); time.sleep(0.8); return r
        last=r; time.sleep(1.3)
    P('FAILED', method, str(last)[:140]); return last
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:120])
PAS='HcgXEnEsgvGowVnSjMmrzSewdx9yGvfXixiuMJPhyW2z'
dump('acct_protocol_admin_state', R('getAccountInfo',[PAS,{'encoding':'base64'}]))
dump('tx_oracle_nft_update', R('getTransaction',['3DnBmapb9r7i6cbYixnQKsWELU2vpDcDgWEujSC3cHspxACjBvVt3hYurupUPMpoDH4NovWAf2TB9SNuCJPZhBDe',{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
dump('tx_oracle_stable_update', R('getTransaction',['SKE9uxvWRqYyexExULfh8Jnz31uYTMnbEGQENnhgU2dAwqScptHv8DGmzuubBRz9dqrsSY2x9ACBAAMZwadsFuV',{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
dump('tx_borrower_repay', R('getTransaction',['fDd684W9goTZX2DAhJtLb2H3L6ZsHQsPWJFKB7sA3mKmyEKLZVYpRS66NC3HiQB72XUVp2WeadRMuU4Ufn3HD3f',{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
dump('tx_borrower_x', R('getTransaction',['X3Vus9UEPaShSh',{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
dump('tx_borrower_44', R('getTransaction',['44tWGzHahXhSNpvgbkja2CL2eddd6rSLbbkb5NXfo33iQ2HmdYDvb9TuDZU41ZaQWLpQJz7vkxnPRAZf2rYzUSRo',{'maxSupportedTransactionVersion':1,'encoding':'jsonParsed'}]))
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
