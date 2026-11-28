import copy
import tempfile
import unittest

import yaml

from policies.validate_manifests import validate_manifest


class ManifestPolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("k8s/deployment.yaml", encoding="utf-8") as stream:
            cls.deployment = yaml.safe_load(stream)

    def assert_policy_failure(self, document, expected_text):
        errors = []
        validate_manifest(document, errors)
        self.assertTrue(
            any(expected_text in error for error in errors),
            f"expected {expected_text!r} in {errors}",
        )

    def test_valid_deployment_passes(self):
        errors = []
        validate_manifest(self.deployment, errors)
        self.assertEqual(errors, [])

    def test_non_root_and_privilege_escalation_are_required(self):
        pod_security = copy.deepcopy(self.deployment)
        pod_security["spec"]["template"]["spec"]["securityContext"]["runAsNonRoot"] = False
        self.assert_policy_failure(pod_security, "pod runAsNonRoot")

        escalation = copy.deepcopy(self.deployment)
        container = escalation["spec"]["template"]["spec"]["containers"][0]
        container["securityContext"]["allowPrivilegeEscalation"] = True
        self.assert_policy_failure(escalation, "allowPrivilegeEscalation")

    def test_capabilities_must_drop_all(self):
        document = copy.deepcopy(self.deployment)
        container = document["spec"]["template"]["spec"]["containers"][0]
        container["securityContext"]["capabilities"]["drop"] = []
        self.assert_policy_failure(document, "drop ALL")

    def test_resource_requests_and_limits_are_required(self):
        document = copy.deepcopy(self.deployment)
        container = document["spec"]["template"]["spec"]["containers"][0]
        container["resources"]["requests"] = {}
        container["resources"]["limits"] = {}
        self.assert_policy_failure(document, "requests")
        self.assert_policy_failure(document, "limits")

    def test_both_health_probes_are_required(self):
        document = copy.deepcopy(self.deployment)
        container = document["spec"]["template"]["spec"]["containers"][0]
        container["livenessProbe"]["httpGet"]["path"] = "/not-health"
        container["readinessProbe"]["httpGet"]["port"] = 8080
        self.assert_policy_failure(document, "livenessProbe")
        self.assert_policy_failure(document, "readinessProbe")

    def test_termination_grace_must_be_30_seconds(self):
        document = copy.deepcopy(self.deployment)
        document["spec"]["template"]["spec"]["terminationGracePeriodSeconds"] = 10
        self.assert_policy_failure(document, "terminationGracePeriodSeconds")

    def test_no_manifests_found_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            import subprocess

            completed = subprocess.run(
                ["python3", "policies/validate_manifests.py", directory],
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 1)
            self.assertIn("No Kubernetes manifest files found", completed.stderr)


if __name__ == "__main__":
    unittest.main()
