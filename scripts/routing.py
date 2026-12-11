#!/usr/bin/env python3
"""Conservative baseline compiler and candidate checks; Python stdlib only."""
import argparse, collections, hashlib, ipaddress, json, pathlib, re, urllib.request

SOURCE = "https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_top500_whitelist.conf"
ALLOWED_GENERAL = {"ipv6","bypass-system","skip-proxy","bypass-tun","dns-server"}
KINDS = {"DOMAIN","DOMAIN-SUFFIX","DOMAIN-KEYWORD","IP-CIDR","IP-CIDR6","GEOIP","RULE-SET","FINAL"}
def sections(text):
    out = {}; key = None
    for line in text.splitlines():
        if re.fullmatch(r"\s*\[[^\]]+\]\s*",line):
            key = line.strip()[1:-1]
            if key in out: raise ValueError("duplicate section")
            out[key] = []
        elif key: out[key].append(line)
    return out
def active(lines):
    return [x.strip() for x in lines if x.strip() and not x.lstrip().startswith(("#",";","//"))]
def parse(line):
    p = tuple(x.strip() for x in line.split(","))
    if p[0] in KINDS and len(p)>=(2 if p[0]=="FINAL" else 3):
        idx=1 if p[0]=="FINAL" else 2
        p=p[:idx]+(p[idx].upper(),)+p[idx+1:]
    if p[0] not in KINDS or len(p)<(2 if p[0]=="FINAL" else 3): raise ValueError("unsupported syntax")
    if p[0]=="FINAL" and len(p)!=2: raise ValueError("invalid FINAL")
    if p[0] in {"IP-CIDR","IP-CIDR6"}:
        ipaddress.ip_network(p[1],strict=False)
        p=p[:1]+(p[1].lower(),)+p[2:]
    if p[0] in {"DOMAIN","DOMAIN-SUFFIX"} and not re.fullmatch(r"[A-Za-z0-9_.-]+",p[1]): raise ValueError("invalid domain")
    if p[0] in {"DOMAIN","DOMAIN-SUFFIX","DOMAIN-KEYWORD"}: p=p[:1]+(p[1].lower(),)+p[2:]
    if p[0]=="RULE-SET" and p[1]!="https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Shadowrocket/AppleNews/AppleNews.list": raise ValueError("unreviewed rule-set")
    if policy(p) not in {"DIRECT","PROXY"}: raise ValueError("nonstandard policy")
    return p
def policy(p): return p[1] if p[0]=="FINAL" else p[2]
def rules(sec):
    r = [parse(x) for x in active(sec["Rule"])]
    if not r or r[-1]!=("FINAL","PROXY") or sum(p[0]=="FINAL" for p in r)!=1: raise ValueError("expected single final PROXY")
    return r
def audit(r):
    covered=[]
    for i,p in enumerate(r):
        if p[0] not in {"DOMAIN","DOMAIN-SUFFIX"}: continue
        h=p[1].lower()
        for j,q in enumerate(r[:i]):
            s=q[1].lower()
            if (q[0]=="DOMAIN-SUFFIX" and (h==s or h.endswith("."+s))) or (q[0]=="DOMAIN" and p[0]=="DOMAIN" and h==s):
                if policy(q)!=policy(p): covered.append({"first":j+1,"later":i+1,"domain":h,"first_policy":policy(q),"later_policy":policy(p)})
                break
    return {"rules":len(r),"identical_duplicates":len(r)-len(set(r)),"policy_counts":dict(collections.Counter(map(policy,r))),"opposite_policy_coverage":covered}
def compile_baseline(text):
    sec=sections(text); old=rules(sec); new=list(dict.fromkeys(old)); general=[]
    for l in active(sec["General"]):
        k=l.split("=",1)[0].strip()
        if k=="update-url": continue
        if k not in ALLOWED_GENERAL: raise ValueError("unknown General setting")
        general.append(l)
    out="\n".join(["# Candidate only; upstream Johnshall / h2y; CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/","# Source: "+SOURCE,"# Deduplicated; stripped update-url, MITM and rewrites.","[General]",*general,"","[Rule]",*(",".join(p) for p in new),""])
    validate(out)
    return out, {"before":audit(old),"after":audit(new),"ordered_dedup":rules(sections(out))==list(dict.fromkeys(old))}
def validate(text):
    sec=sections(text)
    if set(sec)!={"General","Rule"}: raise ValueError("unexpected sections")
    if re.search(r"(?i)ca-p12|ca-passphrase|password\s*=|token\s*=|secret\s*=|@|(?:vmess|vless|trojan|ss)://",text): raise ValueError("potential sensitive material")
    if any(l.split("=",1)[0].strip() not in ALLOWED_GENERAL for l in active(sec["General"])): raise ValueError("unexpected General key")
    r=rules(sec)
    if len(r)!=len(set(r)): raise ValueError("duplicate rules")
    return audit(r)
def main():
    p=argparse.ArgumentParser(); p.add_argument("candidate",type=pathlib.Path); p.add_argument("--upstream",action="store_true"); p.add_argument("--report",type=pathlib.Path); a=p.parse_args()
    text=a.candidate.read_text(encoding="utf-8-sig"); report={"candidate":validate(text),"limitations":"Static checks only; not device connectivity. AppleNews dependency remains mutable."}
    if a.upstream:
        with urllib.request.urlopen(SOURCE,timeout=30) as response: data=response.read(2_000_001)
        if len(data)>2_000_000: raise ValueError("upstream too large")
        proposed, meta=compile_baseline(data.decode("utf-8-sig"))
        old=rules(sections(text)); new=rules(sections(proposed))
        report["upstream"]={"source":SOURCE,"sha256":hashlib.sha256(data).hexdigest(),"rule_count":len(new),"added":len(set(new)-set(old)),"removed":len(set(old)-set(new)),"added_rules":sorted(set(new)-set(old)),"removed_rules":sorted(set(old)-set(new)),"ordered_rules_unchanged":old==new,"general_unchanged":active(sections(text)["General"])==active(sections(proposed)["General"]),"audit":meta["after"]}
    rendered=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if a.report: a.report.write_text(rendered,encoding="utf-8")
    print(rendered)
if __name__=="__main__": main()
