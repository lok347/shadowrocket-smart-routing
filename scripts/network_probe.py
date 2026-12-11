#!/usr/bin/env python3
"""Local, unauthenticated HTTPS probes. No system changes, no credentials or IP logging."""
import argparse, csv, datetime, json, math, os, pathlib, random, statistics, subprocess, time

ROOT=pathlib.Path(__file__).resolve().parents[1]
FIELDS=("http_code","time_namelookup","time_connect","time_appconnect","time_starttransfer","time_total","size_download")
def curl_args(url, proxy, timeout):
    args=["curl","-q","--silent","--show-error","--output",os.devnull,
          "--proto","=https","--connect-timeout",str(min(timeout,8)),
          "--max-time",str(timeout),"--max-filesize","1048576",
          "--write-out","\t".join("%{"+f+"}" for f in FIELDS)]
    # Explicit proxy path OR transparent/TUN path. No inherited environment proxies.
    args+=["--proxy",proxy or "","--noproxy","" if proxy else "*"]
    return args+["--url",url]
def parse_result(code, stdout):
    vals=stdout.strip().split("\t")
    if len(vals)!=len(FIELDS):
        return {"curl_exit":code,"http_status":None,"transport_ok":False,"http_ok":False,"total_ms":None}
    try:
        http=int(vals[0]); times=[round(float(v)*1000,3) for v in vals[1:6]]
        return {"curl_exit":code,"http_status":http,"transport_ok":code==0 and http>0,
                "http_ok":code==0 and 200<=http<400,
                **dict(zip(("dns_ms","connect_ms","tls_ms","ttfb_ms","total_ms"),times)),
                "bytes":int(float(vals[6]))}
    except ValueError:
        return {"curl_exit":code,"http_status":None,"transport_ok":False,"http_ok":False,"total_ms":None}
def probe(url,proxy,timeout):
    try:
        p=subprocess.run(curl_args(url,proxy,timeout),capture_output=True,text=True,timeout=timeout+5)
        return parse_result(p.returncode,p.stdout)
    except subprocess.TimeoutExpired:
        return parse_result(124,"")
def percentile(vals,p):
    if not vals:return None
    return sorted(vals)[max(0,math.ceil(len(vals)*p)-1)]
def summarize(rows):
    grouped={}
    for r in rows:grouped.setdefault((r["endpoint"],r["arm"]),[]).append(r)
    result=[]
    for (endpoint,arm),group in sorted(grouped.items()):
        good=[r["total_ms"] for r in group if r["http_ok"] and r["total_ms"] is not None]
        result.append({"endpoint":endpoint,"arm":arm,"attempts":len(group),
            "transport_success":sum(r["transport_ok"] for r in group),
            "http_success":len(good),"http_success_rate":len(good)/len(group),
            "p50_ms":round(statistics.median(good),3) if good else None,
            "p95_ms":percentile(good,.95),"p95_small_sample":len(good)<30,
            "status_counts":{str(s):sum(r["http_status"]==s for r in group) for s in set(r["http_status"] for r in group)}})
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--proxy",help="Loopback HTTP proxy, e.g. http://127.0.0.1:8118. Omit only for active TUN/transparent route.")
    p.add_argument("--network",required=True,choices=["wifi","ethernet","mobile","other"])
    p.add_argument("--rounds",type=int,default=3,choices=range(1,11))
    p.add_argument("--timeout",type=int,default=15,choices=range(5,31))
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--single",choices=["A","B"],help="One arm only; for separately switched devices, not equivalent to ABBA.")
    a=p.parse_args()
    if a.proxy:
        import re
        if not re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):[0-9]{1,5}",a.proxy):p.error("Only local unauthenticated HTTP proxy accepted")
    if a.out.exists():p.error("Output already exists; choose another local filename")
    endpoints=list(csv.DictReader((ROOT/"tests/probe_endpoints.csv").read_text().splitlines()))
    rows=[]; sequence=[a.single] if a.single else ["A","B","B","A"]
    print("A=original, B=candidate. Keep device, network, node and other modules unchanged.")
    print("Only public HTTPS transport/HTTP response is tested. No login, content validation or actual app success.")
    for block,arm in enumerate(sequence,1):
        input(f"Block {block}/{len(sequence)}: select {arm} config, confirm active routing path, then press Enter: ")
        time.sleep(3)
        for n in range(a.rounds):
            order=endpoints[:];random.Random(1729+n).shuffle(order)
            for ep in order:
                r=probe(ep["url"],a.proxy,a.timeout)
                rows.append(dict(r,endpoint=ep["id"],arm=arm,block=block,round=n+1,
                    timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat()))
                print(arm,ep["id"],r["http_status"],r["curl_exit"],r["total_ms"])
                time.sleep(.5)
    payload={"schema":1,"network":a.network,"path":"explicit_loopback_http" if a.proxy else "operator_confirmed_transparent_or_direct",
        "sequence":sequence,"rounds_per_block":a.rounds,"results":rows,"summary":summarize(rows),
        "limitations":["No route or node verification; operator must confirm active config and same node.","HTTP 2xx/3xx is a probe, not app success; 4xx/5xx reported separately. No redirects followed.","Explicit proxy DNS/connect/TLS timings may describe proxy rather than origin; no exit-IP collection.","Successful-request latency excludes failures; compare success counts first. Small samples are exploratory."]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(payload,f,ensure_ascii=False,indent=2,allow_nan=False)
    print("Local report:",a.out)
if __name__=="__main__":main()
