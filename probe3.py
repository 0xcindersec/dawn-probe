#!/usr/bin/env python3
import os, re, json, time, hashlib, urllib.request, urllib.error, urllib.parse
OUT='/tmp/out3'; FILES=OUT+'/files'; os.makedirs(FILES, exist_ok=True)
LOG=open(OUT+'/out.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
def fetch(method, url, headers=None, data=None, timeout=20):
    h={'User-Agent':UA,'Accept':'*/*'}
    if headers: h.update(headers)
    req=urllib.request.Request(url, method=method, headers=h, data=data)
    try:
        r=urllib.request.urlopen(req, timeout=timeout); body=r.read(); code=r.status; hd=r.headers
    except urllib.error.HTTPError as e:
        body=e.read(); code=e.code; hd=e.headers
    except Exception as e:
        return None, {}, b'', 'ERR '+repr(e)[:200]
    hs={}
    for k,v in hd.items(): hs.setdefault(k.lower(),[]).append(v)
    return code, hs, body, 'ok'
def show(name, code, hs, body, note):
    P('---- %s -> code=%s size=%d %s' % (name, code, len(body), note))
    for k in ('access-control-allow-origin','access-control-allow-credentials','x-ratelimit-remaining','set-cookie'):
        if k in hs: P('   %s: %s' % (k, ' | '.join(hs[k])[:200]))
    if body: P('   body: '+body[:500].decode('utf-8','replace').replace('\n','\\n'))
def save(name, body):
    try: open(os.path.join(FILES,name),'wb').write(body[:200000])
    except Exception: pass
def go(name, method, url, headers=None, data=None):
    code,hs,body,note=fetch(method,url,headers,data)
    show(name,code,hs,body,note); save(name+'.body',body); return code,hs,body
API='https://api.infrastructure.finance'
W='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
W2='9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM'
P('### DAWN PROBE3 START', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
P('### A. unauth admin GET sweep')
paths=['/admin/admins','/admin/arb/decisions','/admin/arb/events','/admin/arb/params','/admin/arb/params/history','/admin/arb/pnl','/admin/arb/routes','/admin/arb/series','/admin/arb/snapshot','/admin/arb/status','/admin/ccip/operator/orders','/admin/ccip/operator/orders/abc','/admin/ccip/operator/status','/admin/me','/admin/monitor/alerts','/admin/monitor/apy','/admin/monitor/m0/orders','/admin/monitor/vault/moves','/building/00000000-0000-0000-0000-000000000000','/change-request','/infra/changes','/infra/labels','/kyc/wallets','/kyc/wallets/'+W,'/points/blacklist','/points/epoch-snapshots','/points/export','/project/all','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/loans','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/building/full','/usdinfra/claim-preview','/usdinfra/claims','/usdinfra/swap/orders','/usdinfra/target-apy','/usdinfra/top-ups','/usdinfra/yield','/vault/holders','/vault/holders/'+W,'/vault/user-stats','/vault/wallet_subscriptions','/admin/admins/1','/admin/arb/mode']
for p in paths:
    code,hs,body,note=fetch('GET',API+p)
    P('A %-55s -> %s %s' % (p, code, body[:80].decode('utf-8','replace').replace('\n',' ')))
P('### A2 auth path-normalization variants')
for name,p in [('slash','/admin/me/'),('upper','/ADMIN/me'),('dslash','//admin/me'),('dot','/admin/./me'),('pct','/admin/%6de'),('semis','/admin/me;x=1'),('trail','/admin/admins/'),('pctslash','/admin%2fme')]:
    code,hs,body,note=fetch('GET',API+p)
    P('A2 %-10s %-22s -> %s %s' % (name, p, code, body[:80].decode('utf-8','replace')))
P('### B. unauth admin mutations')
for name,m,p,body in [('post_admin','POST','/admin/admins',b'{"email":"x@example.com"}'),('put_proj','PUT','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7',b'{}'),('post_val','POST','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/valuation/post',b'{}'),('post_borrow','POST','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/loan/borrow-proposal',b'{}'),('post_deal','POST','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/deal/submit',b'{}'),('del_proj','DELETE','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7',None)]:
    code,hs,b,note=fetch(m,'POST',API+p) if False else fetch(m,'POST',API+p) if False else (None,None,None,None)
    code,hs,b,note=fetch(m,API+p,{'Content-Type':'application/json'},body)
    P('B %-12s %-70s -> %s %s' % (name, m+' '+p, code, b[:100].decode('utf-8','replace')))
P('### C. webhook signature checks')
for name,h,body in [('slack_nohdr',{},b'{}'),('slack_badsig',{'x-slack-signature':'v0=deadbeef','x-slack-request-timestamp':str(int(time.time()))},b'payload=%7B%7D'),('slack_emptysig',{'x-slack-signature':'','x-slack-request-timestamp':str(int(time.time()))},b'payload=%7B%7D'),('slack_nosig_ts',{'x-slack-request-timestamp':str(int(time.time()))},b'payload=%7B%7D')]:
    code,hs,b,note=fetch('POST',API+'/slack/interactive',dict({'Content-Type':'application/x-www-form-urlencoded'},**h),body)
    P('C %-16s -> %s %s' % (name, code, b[:150].decode('utf-8','replace')))
for name,h,body in [('sumsub_nohdr',{},b'{}'),('sumsub_baddigest',{'x-payload-digest':'deadbeef'},b'{}'),('sumsub_empty',{'x-payload-digest':''},b'{}')]:
    code,hs,b,note=fetch('POST',API+'/kyc/webhook',dict({'Content-Type':'application/json'},**h),body)
    P('C %-16s -> %s %s' % (name, code, b[:150].decode('utf-8','replace')))
P('### D. /admin/refresh')
for name,cookie in [('refresh_none',None),('refresh_bad','infrafi_refresh_token=abc.def.ghi')]:
    h={'Content-Type':'application/json'}
    if cookie: h['Cookie']=cookie
    code,hs,b,note=fetch('POST',API+'/admin/refresh',h,b'{}')
    P('D %-14s -> %s %s' % (name, code, b[:150].decode('utf-8','replace')))

# ---- Ed25519 pure python ----
Q = 2**255 - 19; L = 2**252 + 27742317777372353535851937790883648493
def _H(m): return hashlib.sha512(m).digest()
def _inv(x): return pow(x, Q-2, Q)
D = -121665 * _inv(121666) % Q; I = pow(2, (Q-1)//4, Q)
def _xrecover(y):
    xx = (y*y-1) * _inv(D*y*y+1)
    x = pow(xx, (Q+3)//8, Q)
    if (x*x - xx) % Q != 0: x = (x*I) % Q
    if x % 2 != 0: x = Q-x
    return x
BY = 4 * _inv(5) % Q; BX = _xrecover(BY); Bpt = [BX % Q, BY % Q]
def _ed(P,Qp):
    x1,y1=P; x2,y2=Qp
    t = (x1*x2*y1*y2) % Q
    x3=(x1*y2+x2*y1)*_inv(1+D*t); y3=(y1*y2+x1*x2)*_inv(1-D*t)
    return [x3 % Q, y3 % Q]
def _sm(P,e):
    R=[0,1]
    while e:
        if e&1: R=_ed(R,P)
        P=_ed(P,P); e>>=1
    return R
def _enc(P):
    x,y=P; b=bytearray((y | (0<<255)).to_bytes(32,'little')); b[31] |= (x&1)<<7; return bytes(b)
def _pub(seed):
    a=int.from_bytes(_H(seed)[:32],'little'); a &= (1<<254)-8; a |= (1<<254)
    return _enc(_sm(Bpt,a))
def _sign(seed,msg):
    h=_H(seed); a=int.from_bytes(h[:32],'little'); a &= (1<<254)-8; a |= (1<<254)
    r=int.from_bytes(_H(h[32:]+msg),'little') % L
    R=_enc(_sm(Bpt,r)); A=_pub(seed)
    k=int.from_bytes(_H(R+A+msg),'little') % L
    S=(r+k*a) % L
    return R + S.to_bytes(32,'little')
B58='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58e(b):
    n=int.from_bytes(b,'big'); s=''
    while n: n,r=divmod(n,58); s=B58[r]+s
    for x in b:
        if x==0: s='1'+s
        else: break
    return s
P('### E. KYC session signature-binding tests')
seed=os.urandom(32); pub=_pub(seed); wA=b58e(pub)
P('generated wallet A:', wA)
# baseline: challenge for A, sign, session
code,hs,b,note=fetch('POST',API+'/kyc/challenge',{'Content-Type':'application/json'},json.dumps({'wallet':wA}).encode())
P('E challenge A ->', code, b[:300].decode('utf-8','replace'))
try:
    ch=json.loads(b); nonceA=ch['nonce']; msgA=ch['message']; sigA=b58e(_sign(seed, msgA.encode()))
    # baseline
    body=json.dumps({'wallet':wA,'level':'individual','nonce':nonceA,'signature':sigA}).encode()
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E baseline session(A sig A) ->', code, bb[:400].decode('utf-8','replace')); save('kyc_session_baseline.body', bb)
    # replay same request
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E replay same request ->', code, bb[:300].decode('utf-8','replace'))
    # mismatched: challenge for B, sign B-challenge message with A, submit wallet=B
    code,hs,bB,note=fetch('POST',API+'/kyc/challenge',{'Content-Type':'application/json'},json.dumps({'wallet':W2}).encode())
    chB=json.loads(bB); msgB=chB['message']; nonceB=chB['nonce']
    sigA_on_B=b58e(_sign(seed, msgB.encode()))
    body=json.dumps({'wallet':W2,'level':'individual','nonce':nonceB,'signature':sigA_on_B}).encode()
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E cross-wallet: B challenge signed by A, wallet=B ->', code, bb[:400].decode('utf-8','replace')); save('kyc_session_cross.body', bb)
    # mismatch wallet field: challenge for A, sign A message, submit wallet=B, nonce A
    body=json.dumps({'wallet':W2,'level':'individual','nonce':nonceA,'signature':sigA}).encode()
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E wallet-field mismatch (nonce A, wallet B) ->', code, bb[:300].decode('utf-8','replace'))
    # signature by A over a different message (modified text)
    sigBad=b58e(_sign(seed, b'hello'))
    body=json.dumps({'wallet':wA,'level':'individual','nonce':nonceB,'signature':sigBad}).encode()
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E wrong-message sig ->', code, bb[:300].decode('utf-8','replace'))
    # level tampering
    body=json.dumps({'wallet':wA,'level':'basic','nonce':nonceB,'signature':sigA}).encode()
    code,hs,bb,note=fetch('POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
    P('E level=basic ->', code, bb[:300].decode('utf-8','replace'))
except Exception as e:
    P('E ERR', repr(e)[:300])
P('### F. misc probes')
for name,m,p,h,d in [('wdq_u64','GET','/vault/withdrawals/quote?wallet='+W+'&amount=18446744073709551615',None,None),('wdq_i64','GET','/vault/withdrawals/quote?wallet='+W+'&amount=9223372036854775807',None,None),('wdq_1e20','GET','/vault/withdrawals/quote?wallet='+W+'&amount=100000000000000000000',None,None),('meta_other','GET','/project/8ee15173-b7c1-4622-9b5a-5fa3e2f7580c/metadata',None,None),('bld_other','GET','/project/8ee15173-b7c1-4622-9b5a-5fa3e2f7580c/building',None,None),('navhist_3650','GET','/vault/solana/nav/history?days=3650',None,None),('navhist_3651','GET','/vault/solana/nav/history?days=3651',None,None)]:
    code,hs,bb,note=fetch(m,API+p,h,d)
    P('F %-12s -> %s %s' % (name, code, bb[:400].decode('utf-8','replace'))); save(name+'.body', bb)
P('### DAWN PROBE3 DONE')
LOG.close()
