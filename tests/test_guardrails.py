"""Lightweight static guardrail checks, not a Bicep compiler or security audit."""
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Guardrails(unittest.TestCase):
    def setUp(self):
        self.bicep=(ROOT/"infra/main.bicep").read_text()
        self.ai=(ROOT/"infra/modules/ai.bicep").read_text()
        self.preview=(ROOT/".github/workflows/what-if.yml").read_text()

    def test_storage_hardening(self):
        for setting in ("allowSharedKeyAccess: false","allowBlobPublicAccess: false","minimumTlsVersion: 'TLS1_2'"):
            self.assertIn(setting,self.bicep)
    def test_no_http_ingress_declared(self):
        self.assertNotRegex(self.bicep,r"(?m)^\s*ingress:")
    def test_ai_keyless(self):
        self.assertEqual(self.ai.count("disableLocalAuth: true"),2)
    def test_optional_paid_ai_defaults_off(self):
        self.assertIn("param enableAiServices bool = false",self.bicep)
        data=json.loads((ROOT/"infra/parameters.example.json").read_text())
        self.assertFalse(data["parameters"]["enableAiServices"]["value"])
    def test_workflow_preview_only(self):
        self.assertIn("id-token: write",self.preview)
        self.assertIn("deployment group what-if",self.preview)
        self.assertNotIn("deployment group create",self.preview)
        self.assertNotIn("AZURE_CREDENTIALS",self.preview)
    def test_pinned_actions(self):
        for f in (ROOT/".github/workflows").glob("*.yml"):
            for line in f.read_text().splitlines():
                if "uses:" in line:
                    self.assertRegex(line,r"@[0-9a-f]{40}(?:\s|$)")
    def test_identity_assignment(self):
        self.assertIn("type: 'UserAssigned'",self.bicep)
        self.assertIn("principalType: 'ServicePrincipal'",self.ai)

if __name__ == "__main__":
    unittest.main()
