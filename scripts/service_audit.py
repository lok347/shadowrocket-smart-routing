#!/usr/bin/env python3
"""Conservative host-only route analysis: never resolves DNS or claims live connectivity."""
import argparse, csv, json, pathlib
from routing import active, sections, rules, policy
def classify(host, r, skip=()):
    h=host.lower().rstrip(".")
    for s in skip:
        s=s.lower().strip()
        if h==s or (s.startswith("*.") and h.endswith(s[1:])):
            return {"status":"bypass-candidate","possible":["DIRECT"],"evidence":s}
    possible=set(); conditional=[]
    for i,p in enumerate(r,1):
        k=p[0]; v=p[1].lower()
        if k in {"IP-CIDR","IP-CIDR6","GEOIP","RULE-SET"}:
            possible.add(policy(p)); conditional.append(i); continue
        if k=="FINAL" or (k=="DOMAIN" and h==v) or (k=="DOMAIN-SUFFIX" and (h==v or h.endswith("."+v))) or (k=="DOMAIN-KEYWORD" and v in h):
            possible.add(policy(p))
            return {"status":"single-policy" if len(possible)==1 else "conditional","possible":sorted(possible),"first_domain_or_final":i,"rule":",".join(p),"earlier_conditional_rules":conditional}
    raise ValueError("no final")
def analyze(config, hosts):
    sec=sections(config); r=rules(sec)
    skip=[]
    for l in active(sec["General"]):
        if l.startswith("skip-proxy") and "=" in l: skip=l.split("=",1)[1].split(",")
    return [dict(row,**classify(row["host"],r,skip)) for row in csv.DictReader(hosts.splitlines())]
def main():
    p=argparse.ArgumentParser();p.add_argument("config",type=pathlib.Path);p.add_argument("hosts",type=pathlib.Path);p.add_argument("--report",type=pathlib.Path);a=p.parse_args()
    report={"scope":"Host-only conservative model; IP/GEOIP/remote sets are possible, not evaluated; bypass semantics and DNS require device verification.","services":analyze(a.config.read_text(),a.hosts.read_text())}
    data=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if a.report:a.report.write_text(data)
    print(data)
if __name__=="__main__":main()
