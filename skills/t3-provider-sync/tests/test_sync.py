import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import sync  # noqa: E402

SECRET = "sk-SECRET-should-never-leave"

SOURCE = {
    "providerModelPreferences": {"claudeAgent": {"hiddenModels": ["claude-fable-5"], "modelOrder": ["a", "b"]}},
    "defaultModelSelection": {"instanceId": "claudeAgent", "model": "claude-sonnet-5-5"},
    "textGenerationModelSelection": {"instanceId": "agy", "model": "gemini"},
    "mcpServers": {"x": {"token": SECRET}},
    "providerInstances": {
        "claudeAgent": {
            "driver": "claudeAgent", "enabled": True, "usageAccess": "allowed", "newField": 1,
            "config": {"autoCompactWindow": "300000", "homePath": "/Users/me/.claude", "binaryPath": "/opt/claude"},
            "environment": [
                {"name": "ANTHROPIC_API_KEY", "value": SECRET, "sensitive": True},
                {"name": "TOKEN_REDACTED", "value": "", "sensitive": True, "valueRedacted": True},
                {"name": "UNMARKED", "value": SECRET},
                {"name": "CLAUDE_CODE_SUBAGENT_MODEL", "value": "sonnet", "sensitive": False},
            ],
        },
        "agy": {"driver": "antigravity", "displayName": "AG", "accentColor": "#fff", "enabled": True},
    },
}

TARGET = {
    "providerModelPreferences": {"other": {"hiddenModels": ["z"], "modelOrder": []}},
    "providerInstances": {
        "claudeAgent": {
            "driver": "claudeAgent", "enabled": False,
            "config": {"homePath": "/home/me/.claude", "autoCompactWindow": "200000"},
            "environment": [
                {"name": "ANTHROPIC_API_KEY", "value": "", "sensitive": True, "valueRedacted": True},
                {"name": "LOCAL_ONLY", "value": "1", "sensitive": False},
            ],
        },
    },
}


class ExtractTest(unittest.TestCase):
    def test_no_secret_leaves(self):
        out = json.dumps(sync.extract(SOURCE))
        self.assertNotIn(SECRET, out)
        self.assertNotIn("TOKEN_REDACTED", out)
        self.assertNotIn("mcpServers", out)
        self.assertNotIn("homePath", out)
        self.assertNotIn("binaryPath", out)
        self.assertNotIn("usageAccess", out)

    def test_portable_fields_kept(self):
        p = sync.extract(SOURCE)
        self.assertEqual(p["top"]["providerModelPreferences"]["claudeAgent"]["hiddenModels"], ["claude-fable-5"])
        self.assertEqual(p["instances"]["claudeAgent"]["config"], {"autoCompactWindow": "300000"})
        self.assertEqual([e["name"] for e in p["instances"]["claudeAgent"]["environment"]],
                         ["CLAUDE_CODE_SUBAGENT_MODEL"])

    def test_instance_filter_drops_dangling_refs(self):
        p = sync.extract(SOURCE, {"claudeAgent"})
        self.assertEqual(list(p["instances"]), ["claudeAgent"])
        self.assertNotIn("textGenerationModelSelection", p["top"])
        self.assertIn("defaultModelSelection", p["top"])


class MergeTest(unittest.TestCase):
    def test_merge_keeps_local_and_secrets(self):
        m = sync.merge(TARGET, sync.extract(SOURCE))
        ca = m["providerInstances"]["claudeAgent"]
        self.assertTrue(ca["enabled"])
        self.assertEqual(ca["config"], {"homePath": "/home/me/.claude", "autoCompactWindow": "300000"})
        names = [e["name"] for e in ca["environment"]]
        self.assertEqual(names, ["ANTHROPIC_API_KEY", "LOCAL_ONLY", "CLAUDE_CODE_SUBAGENT_MODEL"])
        self.assertIn("other", m["providerModelPreferences"])
        self.assertIn("claudeAgent", m["providerModelPreferences"])
        self.assertIn("agy", m["providerInstances"])

    def test_models_unknown_to_source_keep_target_state(self):
        src = {"hiddenModels": ["b"], "modelOrder": ["a", "b", "c"]}
        dst = {"hiddenModels": ["new", "a"], "modelOrder": ["a", "new", "b", "c"]}
        m = sync.merge_prefs(dst, src)
        self.assertEqual(m["hiddenModels"], ["b", "new"])  # a un-hidden on source, new stays hidden
        self.assertEqual(m["modelOrder"], ["a", "new", "b", "c"])
        self.assertEqual(sync.merge_prefs(m, src), m)
        self.assertEqual(sync.merge_prefs(None, src), dict(src))

    def test_rejects_unknown_top_key(self):
        bad = {"t3ProviderSync": 1, "top": {"mcpServers": {}}, "instances": {}}
        with self.assertRaises(SystemExit):
            sync.merge(TARGET, bad)

    def test_merged_payload_env_is_refiltered(self):
        bad = {"t3ProviderSync": 1, "top": {}, "instances": {
            "claudeAgent": {"environment": [{"name": "K", "value": SECRET, "sensitive": True}]}}}
        self.assertNotIn(SECRET, json.dumps(sync.merge(TARGET, bad)))


class ChangesTest(unittest.TestCase):
    def test_environment_values_are_not_printed(self):
        old = json.loads(json.dumps(TARGET))
        old["providerInstances"]["claudeAgent"]["environment"].append({"name": "UNMARKED", "value": SECRET})
        out = "\n".join(sync.changes(old, sync.merge(old, sync.extract(SOURCE))))
        self.assertNotIn(SECRET, out)
        self.assertIn("claudeAgent.environment: CLAUDE_CODE_SUBAGENT_MODEL", out)


class ApplyTest(unittest.TestCase):
    def test_apply_writes_backup_and_is_idempotent(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "settings.json")
        with open(path, "w") as f:
            json.dump(TARGET, f)
        os.chmod(path, 0o600)
        payload = sync.extract(SOURCE)
        self.assertEqual(sync.apply(path, payload, dry_run=True), 0)
        self.assertEqual(sync.read(path), TARGET)
        self.assertEqual(sync.apply(path, payload, dry_run=False), 0)
        self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o600")
        baks = [n for n in os.listdir(d) if ".bak.t3ps." in n]
        self.assertEqual(len(baks), 1)
        self.assertEqual(oct(os.stat(os.path.join(d, baks[0])).st_mode & 0o777), "0o600")
        self.assertEqual(sync.read(path), sync.merge(TARGET, payload))
        self.assertEqual(sync.apply(path, payload, dry_run=False), 0)
        self.assertEqual(len([n for n in os.listdir(d) if ".bak.t3ps." in n]), 1)


if __name__ == "__main__":
    unittest.main()
