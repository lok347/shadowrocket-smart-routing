import pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from network_probe import curl_args,parse_result,percentile,summarize,probe
class ProbeTests(unittest.TestCase):
    def test_proxy(self):
        a=curl_args("https://example.com/","http://127.0.0.1:8118",15)
        self.assertEqual(a[a.index("--proxy")+1],"http://127.0.0.1:8118")
        self.assertEqual(a[a.index("--noproxy")+1],"")
        self.assertEqual(curl_args("https://example.com/",None,15)[-4:-2],["--noproxy","*"])
    def test_http_success(self):
        r=parse_result(0,"200\t0.01\t0.03\t0.07\t0.1\t0.2\t50")
        self.assertTrue(r["http_ok"]);self.assertEqual(r["total_ms"],200)
    def test_forbidden(self):
        r=parse_result(0,"403\t0.01\t0.03\t0.07\t0.1\t0.2\t50")
        self.assertTrue(r["transport_ok"]);self.assertFalse(r["http_ok"])
    def test_timeout(self):
        self.assertFalse(parse_result(28,"")["transport_ok"])
    def test_summary(self):
        a=dict(parse_result(0,"200\t0\t0\t0\t0\t0.1\t2"),endpoint="x",arm="A")
        b=dict(parse_result(28,""),endpoint="x",arm="A")
        s=summarize([a,b])[0]
        self.assertEqual(s["http_success_rate"],.5);self.assertEqual(s["p95_ms"],100)
        self.assertTrue(s["p95_small_sample"])
    def test_percentile(self):
        self.assertEqual(percentile(list(range(1,21)),.95),19)
