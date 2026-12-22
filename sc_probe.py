#!/usr/bin/env python3
import os, json, time, base64, zlib, urllib.request, urllib.error, struct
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
def get(url, timeout=25):
    try:
        r=urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=timeout); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
    except Exception as e: return None, repr(e).encode()
RPCS=['https://api.mainnet-beta.solana.com','https://solana-rpc.publicnode.com','https://solana.drpc.org']
_ri=[0]
def R(method, params, tries=12):
    last=None
    for t in range(tries):
        u=RPCS[(_ri[0]+t)%len(RPCS)]
        r=post(u, {'jsonrpc':'2.0','id':1,'method':method,'params':params})
        if 'result' in r:
            _ri[0]=(_ri[0]+t+1)%len(RPCS); time.sleep(1.0); return r
        last=r; time.sleep(1.5)
    P('FAILED', method, str(last)[:160]); return last
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:200])
MINT='dawn7ZUF7h7anFuEsDdAU1Y3HYwikwqNMAENZsQJdNL'
VA1='EZ8sq2FNnmqQo254irAMGNp7c6B7DPuKh22SyXAwuXSn'
VA2='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
LOOP='1oopBoJG58DgkUVKkEzKgyG9dvRmpgeEm1AVjoHkF78'
MGR='dmgrEuRb9xTckiafn3wpNHNhKq1uqRwPunnZEGCLP1N'
LPM2='GvEMgNT6GKiYTvg7TskDio6RKzQdCuhwmH55tVCLaJTe'
LPM1='DPny41HgUcrMAmmGZq9BaFaHwxuNJ5GLPjHnCiNMzuE4'
for nm,pk in [('manager',MGR),('lp_mint2',LPM2),('lp_mint1',LPM1)]:
    dump('acct_'+nm, R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
    dump('acct_'+nm+'_b64', R('getAccountInfo',[pk,{'encoding':'base64'}]))
for nm,pk in [('lp2',LPM2),('lp1',LPM1)]:
    dump('supply_'+nm, R('getTokenSupply',[pk]))
# strategies with principal_mint = USD.infra
f=[{'memcmp':{'offset':0,'bytes':'WBC9w4qAP3K'}},{'memcmp':{'offset':42,'bytes':MINT}}]
r=R('getProgramAccounts',[LOOP,{'encoding':'base64','filters':f}])
dump('gpa_strategies', r)
strat_keys=[]
try:
    for x in r['result']:
        strat_keys.append(x['pubkey']); P('STRAT', x['pubkey'], 'len', len(base64.b64decode(x['account']['data'][0])))
except Exception as e: P('gpa strat err', repr(e)[:150])
# all vaults
r=R('getProgramAccounts',[LOOP,{'encoding':'base64','filters':[{'memcmp':{'offset':0,'bytes':'cJJWPqNMczr'}}]}])
dump('gpa_vaults', r)
# loans for each strategy
for i,sk in enumerate(strat_keys):
    r=R('getProgramAccounts',[LOOP,{'encoding':'base64','filters':[{'memcmp':{'offset':0,'bytes':'4URf4twWraU'}},{'memcmp':{'offset':60,'bytes':sk}}]}])
    dump('gpa_loans_s%d'%i, r)
    try: P('LOANS for',sk,[x['pubkey'] for x in r['result']])
    except Exception as e: P('loans err',repr(e)[:100])
# vault stakes for vault2 (offset 8 = vault)
r=R('getProgramAccounts',[LOOP,{'encoding':'base64','filters':[{'memcmp':{'offset':0,'bytes':'ef6BKCu8NbC'}},{'memcmp':{'offset':8,'bytes':VA2}}]}])
dump('gpa_stakes_v2', r)
try: P('STAKES n', len(r['result']))
except Exception: pass
# largest holders
dump('largest_lp2', R('getTokenLargestAccounts',[LPM2]))
dump('largest_lp1', R('getTokenLargestAccounts',[LPM1]))
dump('largest_usdinfra', R('getTokenLargestAccounts',[MINT]))
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
