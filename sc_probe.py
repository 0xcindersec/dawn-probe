#!/usr/bin/env python3
import os, json, time, base64, hashlib, zlib, urllib.request, urllib.error, struct
OUT='/tmp/scout'; os.makedirs(OUT, exist_ok=True)
LOG=open(OUT+'/log.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
def post(url, data, timeout=25, hdr=None):
    h={'content-type':'application/json','User-Agent':'curl/8'}
    if hdr: h.update(hdr)
    req=urllib.request.Request(url, data=json.dumps(data).encode(), headers=h, method='POST')
    try:
        r=urllib.request.urlopen(req, timeout=timeout); return json.loads(r.read())
    except Exception as e:
        return {'error':repr(e)[:200]}
def get(url, timeout=25, hdr=None):
    h={'User-Agent':'Mozilla/5.0'}
    if hdr: h.update(hdr)
    try:
        r=urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout); return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
    except Exception as e: return None, {}, repr(e).encode()
RPCS=['https://api.mainnet-beta.solana.com','https://solana-rpc.publicnode.com','https://solana.drpc.org','https://rpc.ankr.com/solana']
def rpc_call(url, method, params):
    return post(url, {'jsonrpc':'2.0','id':1,'method':method,'params':params}, timeout=30)
RPC=None
for u in RPCS:
    r=rpc_call(u,'getHealth',[])
    P('RPC probe', u, str(r)[:160])
    if 'result' in r or 'error' in r and 'rate' not in str(r).lower():
        if 'result' in r: RPC=u; break
if RPC is None:
    for u in RPCS:
        r=rpc_call(u,'getSlot',[])
        if 'result' in r: RPC=u; break
P('USING RPC', RPC)
def R(method, params):
    r=rpc_call(RPC, method, params)
    if 'error' in r: P('ERR', method, str(r)[:300])
    return r
MINT='dawn7ZUF7h7anFuEsDdAU1Y3HYwikwqNMAENZsQJdNL'
VA1='EZ8sq2FNnmqQo254irAMGNp7c6B7DPuKh22SyXAwuXSn'
VA2='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
LOOP='1oopBoJG58DgkUVKkEzKgyG9dvRmpgeEm1AVjoHkF78'
SQDS='SQDS4ep65T869zMMBKyuUq6aD6EgTu8psMjkvj52pCf'
def dump(name, obj):
    with open(OUT+'/'+name,'w') as f: json.dump(obj,f,indent=1)
    P('WROTE', name, str(obj)[:200])
# 1) mint account
for nm,pk in [('mint',MINT),('vault1',VA1),('vault2',VA2),('loop_program',LOOP)]:
    dump(nm+'_jsonparsed', R('getAccountInfo',[pk,{'encoding':'jsonParsed','commitment':'finalized'}]))
    dump(nm+'_b64', R('getAccountInfo',[pk,{'encoding':'base64','commitment':'finalized'}]))
dump('mint_supply', R('getTokenSupply',[MINT]))
dump('mint_largest', R('getTokenLargestAccounts',[MINT]))
# 2) signatures
for nm,pk in [('mint',MINT),('vault1',VA1),('vault2',VA2)]:
    dump('sigs_'+nm, R('getSignaturesForAddress',[pk,{'limit':60}]))
# 3) anchor idl candidates
def b58encode(b):
    A='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    n=int.from_bytes(b,'big'); s=''
    while n>0: n,r=divmod(n,58); s=A[r]+s
    return '1'*(len(b)-len(b.lstrip(b'\0')))+s
try:
    from solders.pubkey import Pubkey
    from solders.system_program import create_with_seed
    prog=Pubkey.from_string(LOOP)
    cands={}
    for label,seed in [('seed_anchor_idl',  __import__('solders').pubkey.Pubkey.find_program_address([b'anchor:idl'], prog)[0]),
                       ('pda_prog_prefix', Pubkey.find_program_address([bytes(prog), b'anchor:idl'], prog)[0])]:
        cands[label]=str(seed)
    # create_with_seed: sha256(base || seed || owner)
    cws=hashlib.sha256(bytes(prog)+b'anchor:idl'+bytes(prog)).digest()
    cands['create_with_seed']=b58encode(cws)
    dump('idl_candidates', cands)
    for k,v in cands.items():
        r=R('getAccountInfo',[v,{'encoding':'base64'}])
        dump('idl_acct_'+k, r)
        try:
            data=base64.b64decode(r['result']['value']['data'][0])
            P(k,'len',len(data),'head',data[:80].hex())
            for off in (8, 44):
                if len(data)>off+4:
                    ln=struct.unpack_from('<I',data,off)[0]
                    if 0<ln<=len(data)-off-4:
                        try:
                            j=zlib.decompress(data[off+4:off+4+ln]); open(OUT+'/idl_'+k+'.json','wb').write(j); P('IDL DECOMPRESSED',k,len(j), j[:120])
                        except Exception as e: P('zlib fail',k,repr(e)[:100])
        except Exception as e: P('idl parse err',k,repr(e)[:120])
except Exception as e:
    P('solders err', repr(e)[:200])
# 4) recent tx details for vault2 + vault1 + mint (last 15 each)
for nm,pk in [('vault2',VA2),('vault1',VA1),('mint',MINT)]:
    try:
        sigs=json.load(open(OUT+'/sigs_'+nm))['result']
        for i,s in enumerate(sigs[:15]):
            tx=R('getTransaction',[s['signature'],{'maxSupportedTransactionVersion':0,'encoding':'jsonParsed','commitment':'finalized'}])
            dump('tx_%s_%02d'%(nm,i), tx)
    except Exception as e: P('tx err',nm,repr(e)[:150])
# 5) token accounts whose owner is the vault addresses (authority)
for nm,pk in [('vault1',VA1),('vault2',VA2)]:
    dump('tokaccts_'+nm, R('getTokenAccountsByOwner',[pk,{'programId':'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'},{'encoding':'jsonParsed'}]))
    dump('tokaccts_t22_'+nm, R('getTokenAccountsByOwner',[pk,{'programId':'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'},{'encoding':'jsonParsed'}]))
# 6) BSC feed source attempts
for u in ['https://sourcify.dev/server/files/any/56/0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3',
          'https://sourcify.dev/server/check-by-addresses?addresses=0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3&chainIds=56',
          'https://repo.sourcify.dev/contracts/full_match/56/0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3/metadata.json']:
    code,hs,body=get(u); P('SOURCIFY',u,code,body[:300])
    if code==200: open(OUT+'/sourcify_'+hashlib.sha1(u.encode()).hexdigest()[:6],'wb').write(body)
# ipfs metadata for old + new
for nm,hx in [('old','68d11ec2f0a6b624e02550ab4da7778bf30306ee53859c72d422c1c07487142a'),('new','8762c1f0530fa6169c492ca35711d06f5d6a2b2813233d65e1abe161859c23d2')]:
    cid='Qm'+b58encode(bytes.fromhex('1220'+hx))
    for gw in ['https://ipfs.io/ipfs/','https://cloudflare-ipfs.com/ipfs/','https://dweb.link/ipfs/']:
        code,hs,body=get(gw+cid, timeout=20); P('IPFS',nm,gw,code,body[:200])
        if code==200: open(OUT+'/meta_'+nm+'.json','wb').write(body); break
# 7) solscan / defiprime / other web reads via runner
for nm,u in [('defiprime','https://raw.githubusercontent.com/defiprime/defiprime1/master/content/blog/2026-11-05-loopscale-pauses-protocol-genesis-vault-attack.md'),
             ('solscan_v2','https://solscan.io/account/'+VA2),
             ('bscscan_new','https://bscscan.com/address/0x8b7eA48F5F528F5bCf256f75623dA98152Ec95f3#code')]:
    code,hs,body=get(u); P('WEB',nm,code,len(body),body[:200]); 
    if code==200: open(OUT+'/web_'+nm+'.txt','wb').write(body[:2000000])
P('DONE', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
