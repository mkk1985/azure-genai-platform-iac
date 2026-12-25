import copy
import unittest
from evals.run import compiled_checks, static_checks

class CompiledGateTests(unittest.TestCase):
    def setUp(self):
        self.arm={"parameters":{"enableAiServices":{"defaultValue":False}},"resources":[
          {"type":"Microsoft.Storage/storageAccounts","properties":{"allowSharedKeyAccess":False,
               "allowBlobPublicAccess":False,"supportsHttpsTrafficOnly":True,"minimumTlsVersion":"TLS1_2"}},
          {"type":"Microsoft.KeyVault/vaults","properties":{"enableRbacAuthorization":True,"enablePurgeProtection":True}},
          {"type":"Microsoft.App/containerApps","identity":{"type":"UserAssigned"},"properties":{"configuration":{}}},
          {"type":"Microsoft.Resources/deployments","properties":{"template":{"resources":[
            {"type":"Microsoft.Search/searchServices","properties":{"disableLocalAuth":True}},
            {"type":"Microsoft.CognitiveServices/accounts","properties":{"disableLocalAuth":True}}
          ]}}}
        ]}
    def test_static_config(self):
        self.assertTrue(all(static_checks().values()))
    def test_fixture_checks_pass(self):
        self.assertTrue(all(compiled_checks(self.arm).values()))
    def test_shared_key_regression_detected(self):
        self.arm["resources"][0]["properties"]["allowSharedKeyAccess"]=True
        self.assertFalse(compiled_checks(self.arm)["arm_storage_security"])
    def test_public_ingress_regression_detected(self):
        self.arm["resources"][2]["properties"]["configuration"]["ingress"]={"external":True}
        self.assertFalse(compiled_checks(self.arm)["arm_app_no_ingress"])
    def test_missing_search_fails_closed(self):
        self.arm["resources"][3]["properties"]["template"]["resources"].pop(0)
        self.assertFalse(compiled_checks(self.arm)["arm_search_keyless"])
