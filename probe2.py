#!/usr/bin/env python3
import os, re, json, time, urllib.request, urllib.error, urllib.parse
OUT='/tmp/out2'; FILES=OUT+'/files'; os.makedirs(FILES, exist_ok=True)
LOG=open(OUT+'/out.txt','w')
def P(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.write(s+'\n'); LOG.flush()
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
def fetch(method, url, headers=None, data=None, timeout=20):
    h={'User-Agent':UA,'Accept':'*/*'}
    if headers: h.update(headers)
    req=urllib.request.Request(url, method=method, headers=h, data=data)
    t0=time.time()
    try:
        r=urllib.request.urlopen(req, timeout=timeout); body=r.read(); code=r.status; hd=r.headers
    except urllib.error.HTTPError as e:
        body=e.read(); code=e.code; hd=e.headers
    except Exception as e:
        return None, {}, b'', 'ERR '+repr(e)[:200]
    hs={}
    for k,v in hd.items(): hs.setdefault(k.lower(),[]).append(v)
    return code, hs, body, 'time=%.2f'%(time.time()-t0)
KEEP=('server','content-type','location','access-control-allow-origin','access-control-allow-credentials','access-control-allow-methods','access-control-allow-headers','vary','x-ratelimit-limit','x-ratelimit-remaining','retry-after','set-cookie','allow','cache-control')
def show(name, code, hs, body, note, maxbody=700):
    P('---- %s -> code=%s size=%d %s' % (name, code, len(body), note))
    for k in KEEP:
        if k in hs: P('   %s: %s' % (k, ' | '.join(hs[k])[:300]))
    if body: P('   body: '+body[:maxbody].decode('utf-8','replace').replace('\n','\\n'))
    P('')
def save(name, body):
    try: open(os.path.join(FILES,name),'wb').write(body[:300000])
    except Exception: pass
def go(name, method, url, headers=None, data=None, maxbody=700):
    code,hs,body,note=fetch(method,url,headers,data)
    show(name,code,hs,body,note,maxbody); save(name+'.body',body); return code,hs,body
API='https://api.infrastructure.finance'
APP='https://app.infrastructure.finance'
W='4rXteUmbxiXvgLqP14eQwtqkLyVNXVCBHnXyLQ9vZkSh'
W2='9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM'
P('### DAWN PROBE2 START', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
P('### A. API public params')
for name,path in [
 ('nav_hist_nodays','/vault/solana/nav/history'),('nav_hist_d1','/vault/solana/nav/history?days=1'),('nav_hist_d365','/vault/solana/nav/history?days=365'),('nav_hist_neg','/vault/solana/nav/history?days=-1'),('nav_hist_abc','/vault/solana/nav/history?days=abc'),('nav_hist_big','/vault/solana/nav/history?days=999999999999999999999'),('nav_hist_0','/vault/solana/nav/history?days=0'),
 ('nav_eth','/vault/ethereum/nav'),('nav_unknown','/vault/unknown/nav'),('nav_upper','/vault/SOLANA/nav'),('nav_empty','/vault//nav'),('nav_dot','/vault/%2e%2e/nav'),('nav_trav','/vault/solana%2f..%2fadmin%2fme/nav'),
 ('dry_sol','/vault/solana/dry-powder'),('dry_eth','/vault/ethereum/dry-powder'),('dry_unknown','/vault/unknown/dry-powder'),
 ('wd_state','/vault/withdrawals/state'),('wd_state_net','/vault/withdrawals/state?network=solana'),
 ('wd_q_nowallet','/vault/withdrawals/quote'),('wd_q_wallet','/vault/withdrawals/quote?wallet='+W),('wd_q_full','/vault/withdrawals/quote?wallet='+W+'&amount=1000000'),('wd_q_badwallet','/vault/withdrawals/quote?wallet=notawallet&amount=1000000'),('wd_q_neg','/vault/withdrawals/quote?wallet='+W+'&amount=-1'),('wd_q_zero','/vault/withdrawals/quote?wallet='+W+'&amount=0'),('wd_q_huge','/vault/withdrawals/quote?wallet='+W+'&amount=99999999999999999999999999999'),('wd_q_abc','/vault/withdrawals/quote?wallet='+W+'&amount=abc'),('wd_q_sqli','/vault/withdrawals/quote?wallet=%27%20OR%201%3D1--&amount=1'),('wd_q_w2','/vault/withdrawals/quote?wallet='+W2+'&amount=1000000'),
 ('proj_meta','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/metadata'),('proj_meta_missing','/project/00000000-0000-0000-0000-000000000000/metadata'),('proj_meta_bad','/project/doesnotexist/metadata'),('proj_meta_sqli','/project/%27%20OR%201%3D1--/metadata'),
 ('proj_bld','/project/d9e9725c-fb56-4852-b476-71ec5d4e2cc7/building'),('proj_bld_missing','/project/00000000-0000-0000-0000-000000000000/building'),('proj_bld_bad','/project/doesnotexist/building'),
 ('points_w','/points/'+W),('points_w_season','/points/'+W+'?season=1'),('points_w_s0','/points/'+W+'?season=0'),('points_w_s999','/points/'+W+'?season=999'),('points_w_sabc','/points/'+W+'?season=abc'),('points_bad','/points/notawallet'),
 ('lb','/points/leaderboard'),('lb_l10s1','/points/leaderboard?limit=10&season=1'),('lb_lbig','/points/leaderboard?limit=100000'),('lb_lneg','/points/leaderboard?limit=-1'),('lb_labc','/points/leaderboard?limit=abc'),('lb_s0','/points/leaderboard?season=0'),
 ('rank_w','/points/leaderboard/rank/'+W),('rank_bad','/points/leaderboard/rank/notawallet'),
 ('season_cur','/season/current'),('seasons','/seasons'),('sdn','/sanctions/sdn-list'),('backing','/transparency/backing'),
 ('kyc_status_w','/kyc/status?wallet='+W),('kyc_status_none','/kyc/status'),('kyc_status_bad','/kyc/status?wallet=notawallet'),
 ('project_all','/project/all'),('project_cap','/project/capital-by-type'),
 ('admin_me_noauth','/admin/me'),('admin_me_nulltok','/admin/me'),('admin_logout','/admin/logout'),
]:
    if name=='admin_me_nulltok':
        go(name,'GET',API+path,{'x-auth-token':'null'})
    elif name=='admin_logout':
        go(name,'POST',API+path,{'Content-Type':'application/json'},b'{}')
    else:
        go(name,'GET',API+path)
P('### B. Auth-header confusion on admin routes')
for name,hdr in [('tok_empty',{'x-auth-token':''}),('tok_null',{'x-auth-token':'null'}),('tok_undef',{'x-auth-token':'undefined'}),('tok_bearer',{'Authorization':'Bearer null'}),('tok_jwt_none',{'x-auth-token':'eyJhbGciOiJub25lIn0.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiIsImV4cCI6OTk5OTk5OTk5OX0.'}),('tok_arbitrary',{'x-auth-token':'1'})]:
    go('adm_'+name,'GET',API+'/admin/admins',hdr)
P('### C. /admin/login probes')
for name,body,ct in [
 ('login_empty',b'{}','application/json'),
 ('login_email_only',json.dumps({'email':'admin@usd.tel'}).encode(),'application/json'),
 ('login_bad',json.dumps({'email':'admin@usd.tel','password':'wrongpassword123'}).encode(),'application/json'),
 ('login_sqli1',json.dumps({'email':"' OR '1'='1",'password':'x'}).encode(),'application/json'),
 ('login_sqli2',json.dumps({'email':'admin@usd.tel\' --','password':'x'}).encode(),'application/json'),
 ('login_noemail',json.dumps({'email':'nosuch@example.com','password':'x'}).encode(),'application/json'),
 ('login_form',b'email=admin%40usd.tel&password=x','application/x-www-form-urlencoded'),
]:
    go(name,'POST',API+'/admin/login',{'Content-Type':ct},body)
P('### D. CORS origin tests')
for name,origin in [('cors_app','https://app.infrastructure.finance'),('cors_app_suffix','https://app.infrastructure.finance.evil.com'),('cors_prefix','https://evilapp.infrastructure.finance'),('cors_null','null'),('cors_localhost','http://localhost:3000'),('cors_evil','https://evil.example')]:
    go(name,'GET',API+'/project',{'Origin':origin},maxbody=120)
go('cors_opt_admin','OPTIONS',API+'/admin/me',{'Origin':'https://evil.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'x-auth-token'},maxbody=200)
P('### E. KYC POST probes')
for name,body in [('kyc_challenge_empty',b'{}'),('kyc_challenge_w',json.dumps({'wallet':W}).encode()),('kyc_challenge_bad',json.dumps({'wallet':'notawallet'}).encode()),('kyc_challenge_extra',json.dumps({'wallet':W,'callback':'http://169.254.169.254/','redirect':'https://evil.example'}).encode())]:
    go(name,'POST',API+'/kyc/challenge',{'Content-Type':'application/json'},body)
for name,body in [('kyc_session_empty',b'{}'),('kyc_session_bad',b'{"wallet":"x"}')]:
    go(name,'POST',API+'/kyc/session',{'Content-Type':'application/json'},body)
P('### F. APP /api/infrafi proxy probes')
for name,path in [
 ('px_health','/api/infrafi/health'),('px_root','/api/infrafi/'),('px_project','/api/infrafi/project'),('px_openapi','/api/infrafi/openapi.json'),
 ('px_kyc','/api/infrafi/kyc/status?wallet='+W),('px_kyc_none','/api/infrafi/kyc/status'),
 ('px_wdq','/api/infrafi/vault/withdrawals/quote?wallet='+W+'&amount=1000000'),('px_wdstate','/api/infrafi/vault/withdrawals/state'),
 ('px_nav','/api/infrafi/vault/solana/nav'),('px_navhist','/api/infrafi/vault/solana/nav/history?days=7'),
 ('px_admin','/api/infrafi/admin/admins'),('px_admin_me','/api/infrafi/admin/me'),
 ('px_trav1','/api/infrafi/../admin/admins'),('px_trav2','/api/infrafi/%2e%2e/admin/admins'),('px_trav3','/api/infrafi/..%2fadmin%2fadmins'),('px_dslash','/api/infrafi//admin/admins'),('px_abs','/api/infrafi/http://example.com/'),
 ('px_evilpath','/api/infrafi/project?x=1&y=2'),
]:
    go(name,'GET',APP+path,maxbody=400)
go('px_post_kyc','POST',APP+'/api/infrafi/kyc/challenge',{'Content-Type':'application/json'},json.dumps({'wallet':W}).encode())
go('px_post_login','POST',APP+'/api/infrafi/admin/login',{'Content-Type':'application/json'},b'{"email":"admin@usd.tel","password":"wrong"}')
P('### G. APP static extras')
for name,path in [('app_map1','/_next/static/chunks/38n3jiywpsy96.js.map'),('app_map2','/_next/static/chunks/2g7g24vhzf4m6.js.map'),('app_sec','/.well-known/security.txt'),('app_docs','/docs')]:
    go(name,'GET',APP+path,maxbody=200)
P('### H. API method override')
go('override1','GET',API+'/admin/me',{'X-HTTP-Method-Override':'POST'})
go('api_head','HEAD',API+'/project')
P('### DAWN PROBE2 DONE')
LOG.close()
