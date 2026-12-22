#!/usr/bin/env python3
import os, json, time, base64, zlib, urllib.request, urllib.error, struct
OUT='/tmp/scout'; os.makedirs(OUT, exist_ok=True)
LOG=open(OUT+'/log.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
def post(url, data, timeout=30):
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
def R(method, params, tries=10):
    global _ri
    last=None
    for t in range(tries):
        u=RPCS[(_ri+t)%len(RPCS)]
        r=post(u, {'jsonrpc':'2.0','id':1,'method':method,'params':params})
        if 'result' in r:
            _ri=(_ri+t+1)%len(RPCS); time.sleep(0.7); return r
        last=r; time.sleep(1.2)
    P('FAILED', method, str(last)[:120]); return last
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:200])
MINT='dawn7ZUF7h7anFuEsDdAU1Y3HYwikwqNMAENZsQJdNL'
VA1='EZ8sq2FNnmqQo254irAMGNp7c6B7DPuKh22SyXAwuXSn'
VA2='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
IDLC={'cws_prog':'CaW3GrJGPCTe8rdDy5ayzhr1iSEsEZWTfLdBxfgjboBo','cws_base':'8jaPDEbzjkgJT8qTgMwCxbVUZt3p2MoMsCovyNyuNShD','pda':'AB14B422NmCBGzias6NHeVb8dy2mFm8Xd4kYStQci7Ey'}
for k,v in IDLC.items():
    r=R('getAccountInfo',[v,{'encoding':'base64'}]); dump('idl_acct_'+k, r)
    try:
        val=r['result']['value']; data=base64.b64decode(val['data'][0]); P(k,'owner',val['owner'],'len',len(data),'head',data[:120].hex())
        open(OUT+'/idl_raw_'+k+'.bin','wb').write(data)
        for off in (0,8,32,36,40,44):
            if len(data)>off+4:
                ln=struct.unpack_from('<I',data,off)[0]
                if 0<ln<=len(data)-off-4:
                    try:
                        j=zlib.decompress(data[off+4:off+4+ln]); open(OUT+'/idl_'+k+'.json','wb').write(j); P('IDL OK',k,off,len(j),j[:120])
                    except Exception: pass
    except Exception as e: P('idl err',k,repr(e)[:150])
A='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58(b):
    n=int.from_bytes(b,'big'); s=''
    while n>0: n,r=divmod(n,58); s=A[r]+s
    return '1'*(len(b)-len(b.lstrip(b'\0')))+s
slices={'P0_9':9,'P1_41':41,'P2_42':42,'P3_73':73,'P4_74':74,'P5_104':104,'P6_106':106,'P7_136':136}
for vn,vaddr in [('vault1',VA1),('vault2',VA2)]:
    r=R('getAccountInfo',[vaddr,{'encoding':'base64'}]); b=base64.b64decode(r['result']['value']['data'][0]); open(OUT+'/'+vn+'.bin','wb').write(b)
    for k,o in slices.items():
        pk=b58(b[o:o+32]); dump('acct_%s_%s'%(vn,k), R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
for nm,pk in [('authority4X9','4X9oEExyxYVzWzXWame931CCAF7XbgCbp9ZKg4ECW4Hi'),('mintAuthAm4','Am4facCvkQkHjwSArPX8Jqxs1ss14XMoC8JkTV3BDG95')]:
    dump('acct_'+nm, R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
    dump('acct_'+nm+'_b64', R('getAccountInfo',[pk,{'encoding':'base64'}]))
for nm,pk in [('vault1',VA1),('vault2',VA2)]:
    for tp,tn in [('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','tok'),('TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb','t22')]:
        dump('tokaccts_%s_%s'%(tn,nm), R('getTokenAccountsByOwner',[pk,{'programId':tp},{'encoding':'jsonParsed'}]))
dump('mint_largest', R('getTokenLargestAccounts',[MINT]))
for nm,pk in [('vault2',VA2),('vault1',VA1),('mint',MINT)]:
    sr=R('getSignaturesForAddress',[pk,{'limit':12}]); dump('sigs2_'+nm, sr)
    try: sigs=sr['result']
    except Exception: continue
    for i,s in enumerate(sigs[:8]):
        dump('tx2_%s_%02d'%(nm,i), R('getTransaction',[s['signature'],{'maxSupportedTransactionVersion':0,'encoding':'jsonParsed'}]))
for nm,ad in [('new','0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3'),('old','0x15a6f1f2705b3916b5b1d2b19b10f320778744c1')]:
    for u in ['https://sourcify.dev/server/v2/contract/56/%s?fields=all'%ad,'https://sourcify.dev/server/v2/contract/56/%s'%ad]:
        code,body=get(u); P('SOURCIFY2',nm,code,len(body),body[:160])
        if code==200: open(OUT+'/sourcify_'+nm+'.json','wb').write(body); break
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
# trigger 1797920763
