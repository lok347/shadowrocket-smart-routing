import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from service_audit import classify
class ServiceAudit(unittest.TestCase):
    def test_suffix(self):
        r=[("DOMAIN-SUFFIX","example.com","DIRECT"),("FINAL","PROXY")]
        self.assertEqual(classify("a.example.com",r)["possible"],["DIRECT"])
        self.assertEqual(classify("notexample.com",r)["possible"],["PROXY"])
    def test_uncertain(self):
        r=[("GEOIP","CN","DIRECT"),("FINAL","PROXY")]
        self.assertEqual(classify("example.com",r)["status"],"conditional")
    def test_same_policy(self):
        r=[("IP-CIDR","1.0.0.0/8","DIRECT"),("DOMAIN","example.com","DIRECT"),("FINAL","PROXY")]
        self.assertEqual(classify("example.com",r)["status"],"single-policy")
    def test_bypass(self):
        self.assertEqual(classify("a.local",[("FINAL","PROXY")],["*.local"])["status"],"bypass-candidate")
