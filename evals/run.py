"""Offline static and optional compiled ARM configuration gates.
Not a substitute for Azure Policy, deployment validation, or penetration testing.
"""
import argparse
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def static_checks():
    main=(ROOT/"infra/main.bicep").read_text()
    ai=(ROOT/"infra/modules/ai.bicep").read_text()
    ci=(ROOT/".github/workflows/what-if.yml").read_text()
    params=json.loads((ROOT/"infra/parameters.example.json").read_text())["parameters"]
    checks={
      "https_only":"supportsHttpsTrafficOnly: true" in main,
      "no_shared_key":"allowSharedKeyAccess: false" in main,
      "no_anonymous_blobs":"allowBlobPublicAccess: false" in main and "publicAccess: 'None'" in main,
      "tls_12":"minimumTlsVersion: 'TLS1_2'" in main,
      "key_vault_rbac":"enableRbacAuthorization: true" in main,
      "key_vault_retention":"enablePurgeProtection: true" in main and "softDeleteRetentionInDays: 90" in main,
      "no_http_ingress":not re.search(r"(?m)^\s*ingress:",main),
      "user_assigned_identity":"type: 'UserAssigned'" in main,
      "ai_keys_disabled":ai.count("disableLocalAuth: true")==2,
      "optional_ai_off":params["enableAiServices"]["value"] is False,
      "optional_data_access_off":params["grantDataAccess"]["value"] is False,
      "oidc_preview_only":"id-token: write" in ci and "deployment group what-if" in ci
                          and "deployment group create" not in ci and "AZURE_CREDENTIALS" not in ci,
    }
    return checks

def collect_resources(template):
    for resource in template.get("resources",[]):
        yield resource
        child=resource.get("properties",{}).get("template")
        if isinstance(child,dict):
            yield from collect_resources(child)
        if isinstance(resource.get("resources"),list):
            yield from collect_resources({"resources":resource["resources"]})

def compiled_checks(template):
    resources=list(collect_resources(template))
    by_type={}
    for item in resources:
        by_type.setdefault(item["type"].lower(),[]).append(item)
    def all_have(resource_type,predicate):
        entries=by_type.get(resource_type.lower(),[])
        return bool(entries) and all(predicate(e) for e in entries)
    def props(r): return r.get("properties",{})
    return {
      "arm_storage_security":all_have("Microsoft.Storage/storageAccounts",lambda r:
           props(r).get("allowSharedKeyAccess") is False and props(r).get("allowBlobPublicAccess") is False
           and props(r).get("supportsHttpsTrafficOnly") is True and props(r).get("minimumTlsVersion")=="TLS1_2"),
      "arm_vault_security":all_have("Microsoft.KeyVault/vaults",lambda r:
           props(r).get("enableRbacAuthorization") is True and props(r).get("enablePurgeProtection") is True),
      "arm_app_no_ingress":all_have("Microsoft.App/containerApps",lambda r:
           "ingress" not in props(r).get("configuration",{}) and r.get("identity",{}).get("type")=="UserAssigned"),
      "arm_search_keyless":all_have("Microsoft.Search/searchServices",lambda r:props(r).get("disableLocalAuth") is True),
      "arm_openai_keyless":all_have("Microsoft.CognitiveServices/accounts",lambda r:props(r).get("disableLocalAuth") is True),
      "arm_ai_opt_in":template.get("parameters",{}).get("enableAiServices",{}).get("defaultValue") is False,
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--arm-template",type=Path,help="Optional compiled ARM JSON emitted by az bicep build")
    a=parser.parse_args()
    checks=static_checks()
    if a.arm_template:
        checks.update(compiled_checks(json.loads(a.arm_template.read_text())))
    print(json.dumps({"suite":"platform_configuration","mode":"static+compiled" if a.arm_template else "static",
                      "total":len(checks),"passed":sum(checks.values()),"checks":checks},indent=2))
    return 0 if all(checks.values()) else 1

if __name__=="__main__":
    raise SystemExit(main())
