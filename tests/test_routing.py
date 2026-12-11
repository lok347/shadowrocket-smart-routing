import pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from routing import compile_baseline, validate, sections, rules
FIX="""[General]
ipv6 = false
update-url = https://example.invalid/a
[Rule]
DOMAIN-SUFFIX,example.com,DIRECT
DOMAIN-SUFFIX,example.com,DIRECT
DOMAIN-SUFFIX,sub.example.com,PROXY
GEOIP,CN,DIRECT
FINAL,PROXY
[MITM]
ca-passphrase = TEST_SECRET
[URL Rewrite]
synthetic
"""
class Tests(unittest.TestCase):
    def test_order(self):
        out,report=compile_baseline(FIX)
        self.assertTrue(report["ordered_dedup"])
        self.assertEqual(report["after"]["rules"],4)
        self.assertEqual(len(report["after"]["opposite_policy_coverage"]),1)
        self.assertEqual(rules(sections(out))[0],("DOMAIN-SUFFIX","example.com","DIRECT"))
    def test_secrets(self):
        out,_=compile_baseline(FIX)
        for value in ("TEST_SECRET","[MITM]","[URL Rewrite]"): self.assertNotIn(value,out)
        self.assertFalse(any(line.strip().startswith("update-url") for line in sections(out)["General"]))
    def test_final(self):
        with self.assertRaises(ValueError): compile_baseline(FIX.replace("FINAL,PROXY","FINAL,DIRECT"))
    def test_policy(self):
        with self.assertRaises(ValueError): compile_baseline(FIX.replace("GEOIP,CN,DIRECT","GEOIP,CN,Custom"))
    def test_unknown_general(self):
        with self.assertRaises(ValueError): compile_baseline(FIX.replace("ipv6 = false","unknown = true"))
    def test_upstream_mixed_case(self):
        out,report=compile_baseline(FIX.replace(',DIRECT',',Direct').replace(',PROXY',',Proxy'))
        self.assertEqual(report['after']['rules'],4)
        self.assertEqual(rules(sections(out))[-1],('FINAL','PROXY'))
    def test_candidate(self):
        f=pathlib.Path(__file__).resolve().parents[1]/"candidate/sr_smart_routing_v0.1.conf"
        self.assertEqual(validate(f.read_text())["rules"],777)
