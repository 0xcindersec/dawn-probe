#!/usr/bin/env python3
import os, json, time, base64, hashlib, zlib, urllib.request, urllib.error, struct
OUT='/tmp/scout'; os.makedirs(OUT, exist_ok=True)
LOG=open(OUT+'/log.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
def post(url, data, timeout=30, hdr=None):
    h={'content-type':'application/json','User-Agent':'curl/8'}
    if hdr: h.update(hdr)
    req=urllib.request.Request(url, data=json.dumps(data).encode(), headers=h, method='POST')
    try:
        r=urllib.request.urlopen(req, timeout=timeout); return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: body=e.read()[:200]; return {'error':str(e)+' '+body.decode('utf8','replace')}
        except Exception: return {'error':str(e)}
    except Exception as e: return {'error':repr(e)[:200]}
def get(url, timeout=25, hdr=None):
    h={'User-Agent':'Mozilla/5.0'}
    if hdr: h.update(hdr)
    try:
        r=urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout); return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
    except Exception as e: return None, {}, repr(e).encode()
RPCS=['https://api.mainnet-beta.solana.com','https://solana-rpc.publicnode.com','https://solana.drpc.org','https://rpc.ankr.com/solana']
_ri=[0]; _rl={}
def rpc_call(url, method, params):
    return post(url, {'jsonrpc':'2.0','id':1,'method':method,'params':params}, timeout=30)
def R(method, params, tries=8, allow429=True):
    global _ri
    last=None
    for t in range(tries):
        u=RPCS[(_ri+t)%len(RPCS)]
        if _rl.get(u,0)>time.time(): time.sleep(min(3, _rl[u]-time.time()+0.2))
        r=rpc_call(u, method, params)
        s=str(r)
        if 'result' in r:
            _ri=(_ri+t)%len(RPCS); return r
        if '429' in s or 'Too Many' in s or 'rate' in s.lower():
            _rl[u]=time.time()+2.5*(t+1); last=r; time.sleep(0.8); continue
        # method/param error -> don't retry many
        last=r; time.sleep(0.5)
    return last or {'error':'none'}
RPC='https://api.mainnet-beta.solana.com'
MINT='dawn7ZUF7h7anFuEsDdAU1Y3HYwikwqNMAENZsQJdNL'
VA1='EZ8sq2FNnmqQo254irAMGNp7c6B7DPuKh22SyXAwuXSn'
VA2='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
LOOP='1oopBoJG58DgkUVKkEzKgyG9dvRmpgeEm1AVjoHkF78'
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:180])
# IDL candidates
from solders.pubkey import Pubkey
prog=Pubkey.from_string(LOOP)
cands={}
try:
    base=Pubkey.find_program_address([], prog)[0]
    cands['cws_base_pda']=str(Pubkey.create_with_seed(base,'anchor:idl',prog))
except Exception as e: P('cws err',e)
try: cands['cws_prog']=str(Pubkey.create_with_seed(prog,'anchor:idl',prog))
except Exception as e: P('cws2 err',e)
try: cands['pda_anchoridl']=str(Pubkey.find_program_address([b'anchor:idl'],prog)[0])
except Exception as e: P('pda err',e)
dump('idl_candidates', cands)
for k,v in cands.items():
    r=R('getAccountInfo',[v,{'encoding':'base64'}])
    dump('idl_acct_'+k, r)
    try:
        val=r['result']['value']; data=base64.b64decode(val['data'][0]); P(k,'len',len(data),'head',data[:100].hex())
        open(OUT+'/idl_raw_'+k+'.bin','wb').write(data)
        for off in (0,8,32,40,44,36):
            if len(data)>off+4:
                ln=struct.unpack_from('<I',data,off)[0]
                if 0<ln<=len(data)-off-4:
                    for start in (off+4,):
                        try:
                            j=zlib.decompress(data[start:start+ln]); open(OUT+'/idl_'+k+'.json','wb').write(j); P('IDL OK',k,off,len(j),j[:100])
                        except Exception as e: pass
    except Exception as e: P('idl parse err',k,repr(e)[:150])
# vault pubkey candidates
slices={'P0_9':9,'P1_42':42,'P2_74':74,'P3_106':106}
A='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58(b):
    n=int.from_bytes(b,'big'); s=''
    while n>0: n,r=divmod(n,58); s=A[r]+s
    return '1'*(len(b)-len(b.lstrip(b'\0')))+s
for vn,vaddr in [('vault1',VA1),('vault2',VA2)]:
    r=R('getAccountInfo',[vaddr,{'encoding':'base64'}]); b=base64.b64decode(r['result']['value']['data'][0]); open(OUT+'/'+vn+'.bin','wb').write(b)
    for k,o in slices.items():
        pk=b58(b[o:o+32]); dump('acct_%s_%s'%(vn,k), R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
    # tail pubkey guess at 136/137/138
    for o in (136,137,138):
        pk=b58(b[o:o+32]); P(vn,'tail',o,pk)
# extra accounts
for nm,pk in [('authority4X9',  '4X9oEExyxYVzWzXWame931CCAF7XbgCbp9ZKg4ECW4Hi'),
              ('mintAuthAm4',    'Am4facCvkQkHjwSArPX8Jqxs1ss14XMoC8JkTV3BDG95'),
              ('usdc',           'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v')]:
    dump('acct_'+nm, R('getAccountInfo',[pk,{'encoding':'jsonParsed'}]))
    dump('acct_'+nm+'_b64', R('getAccountInfo',[pk,{'encoding':'base64'}]))
    dump('sigs_'+nm, R('getSignaturesForAddress',[pk,{'limit':20}]))
# token accounts of vaults
for nm,pk in [('vault1',VA1),('vault2',VA2)]:
    for tp,tn in [('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA','tok'),('TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb','t22')]:
        dump('tokaccts_%s_%s'%(tn,nm), R('getTokenAccountsByOwner',[pk,{'programId':tp},{'encoding':'jsonParsed'}]))
dump('mint_largest', R('getTokenLargestAccounts',[MINT]))
dump('mint_supply', R('getTokenSupply',[MINT]))
# txs
for nm,fn in [('vault2','sigs_vault2'),('vault1','sigs_vault1'),('mint','sigs_mint')]:
    sigs=[]
    for src in ['/tmp/scout/'+fn, '/tmp/scout2/'+fn]:
        try: sigs=json.load(open(src))['result']; break
        except Exception: pass
    for i,s in enumerate(sigs[:10]):
        dump('tx_%s_%02d'%(nm,i), R('getTransaction',[s['signature'],{'maxSupportedTransactionVersion':0,'encoding':'jsonParsed'}]))
        time.sleep(0.4)
# sourcify v2
for nm,ad in [('new','0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3'),('old','0x15a6f1f2705b3916b5b1d2b19b10f320778744c1')]:
    for u in ['https://sourcify.dev/server/v2/contract/56/%s?fields=all'%ad,'https://sourcify.dev/server/v2/contract/56/%s?fields=sources'%ad]:
        code,hs,body=get(u); P('SOURCIFY2',nm,u[-30:],code,len(body),body[:200])
        if code==200: open(OUT+'/sourcify_'+nm+'.json','wb').write(body); break
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
