#!/usr/bin/env python3
import os, json, time, base64, hashlib, zlib, urllib.request, urllib.error, struct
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
            _ri[0]=(_ri[0]+t+1)%len(RPCS); time.sleep(1.0); return r
        last=r; time.sleep(1.5)
    P('FAILED', method, str(last)[:160]); return last
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:180])
BORROWER='AVvbWjgpVrFtYVaUA9RfsGy8VfqMNeum5FdQfQkd9hqH'
LPM2='GvEMgNT6GKiYTvg7TskDio6RKzQdCuhwmH55tVCLaJTe'
LPM1='DPny41HgUcrMAmmGZq9BaFaHwxuNJ5GLPjHnCiNMzuE4'
STRAT2='836SQM4FLXELjrSu2cLLvi32aiqn22uNbZsZvBNdDHFm'
PROGDATA='8KbXd8ATqDQQTozYv2TsCzHUDoiRyWe4DmzHdmJLgdNj'
MINT='dawn7ZUF7h7anFuEsDdAU1Y3HYwikwqNMAENZsQJdNL'
dump('acct_borrower', R('getAccountInfo',[BORROWER,{'encoding':'jsonParsed'}]))
dump('acct_borrower_b64', R('getAccountInfo',[BORROWER,{'encoding':'base64'}]))
dump('sigs_borrower', R('getSignaturesForAddress',[BORROWER,{'limit':15}]))
for nm,pk in [('mi1','6TBbDMm1uoVbxVrcs8bWnmoyuks4wzHNyQqX3GaEFcgB'),('mi2','2n8RnH1MmBxQxPB7NZFaqFzuZkC4A29KUp7Lok5XJT8X'),('mi3','ArrDMTnfLj5mZnKGyjW1Y1xZ9QzZARRn2W8XS91vC6Z4'),('mi4','8qxsXNLCcWABtoMPMuqRBviX954P1QYfwUo1geD24FLo'),('mi5','AijkbQHrB2WBQb4sDdduATDXPxsCVV9fLguja6Gkn6tC')]:
    dump('acct_'+nm, R('getAccountInfo',[pk,{'encoding':'base64'}]))
r=R('getAccountInfo',[PROGDATA,{'encoding':'base64'}])
try:
    val=r['result']['value']; data=base64.b64decode(val['data'][0])
    P('PROGDATA lamports',val['lamports'],'owner',val['owner'],'len',len(data))
    # upgradeable loader state: enum 4 bytes (3=ProgramData), slot u64, Option<Pubkey> authority
    tag=struct.unpack_from('<I',data,0)[0]; slot=struct.unpack_from('<Q',data,4)[0]; opt=struct.unpack_from('<I',data,12)[0]
    P('PROGDATA tag',tag,'slot',slot,'has_auth',opt,'authority', data[16:48].hex() if opt else None)
    # put authority base58 loosely via jsonParsed
    dump('acct_progdata_jsonparsed', R('getAccountInfo',[PROGDATA,{'encoding':'jsonParsed'}]))
    prog=data[45:]
    P('PROGRAM bytes',len(prog),'sha256',hashlib.sha256(prog).hexdigest(),'first8',prog[:8].hex())
    open(OUT+'/program_sha.txt','w').write(hashlib.sha256(prog).hexdigest()+' '+str(len(prog)))
except Exception as e: P('progdata err',repr(e)[:200])
for nm,pk in [('lpm2',LPM2),('lpm1',LPM1),('strat2',STRAT2)]:
    dump('sigs2_'+nm, R('getSignaturesForAddress',[pk,{'limit':12}]))
    try:
        sigs=json.load(open(OUT+'/sigs2_'+nm))['result']
        for i,s in enumerate(sigs[:6]):
            dump('tx3_%s_%02d'%(nm,i), R('getTransaction',[s['signature'],{'maxSupportedTransactionVersion':0,'encoding':'jsonParsed'}]))
    except Exception as e: P('sig err',nm,repr(e)[:120])
dump('largest_lp2_b', R('getTokenLargestAccounts',[LPM2]))
dump('largest_usd_b', R('getTokenLargestAccounts',[MINT]))
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
