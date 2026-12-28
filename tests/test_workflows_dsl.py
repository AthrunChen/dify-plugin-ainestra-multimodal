import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = ROOT / "workflows"
TOOLS_DIR = ROOT / "tools"

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


class TestMultimodalDifyDSLTemplates(unittest.TestCase):
    def setUp(self):
        self.tool_names = {p.stem for p in TOOLS_DIR.glob("*.yaml")}
        self.dsl_files = sorted(WORKFLOWS_DIR.glob("*.yml"))

    def test_combo_workflows_exist_and_reference_valid_tools(self):
        self.assertGreaterEqual(len(self.dsl_files), 2)
        for path in self.dsl_files:
            with self.subTest(workflow=path.name):
                raw = path.read_text(encoding="utf-8")
                self.assertNotIn("sk-", raw, f"Hardcoded API key found in {path.name}")
                self.assertIn("\nkind: app\n", raw)
                self.assertIn("  mode: workflow\n", raw)
                self.assertIn("  graph:\n", raw)

                node_ids = set(re.findall(r"(?m)^      - id:\s+([a-zA-Z0-9_-]+)\s*$", raw))
                sources = re.findall(r"(?m)^        source:\s+([a-zA-Z0-9_-]+)\s*$", raw)
                targets = re.findall(r"(?m)^        target:\s+([a-zA-Z0-9_-]+)\s*$", raw)
                self.assertGreaterEqual(len(node_ids), 5)
                self.assertEqual(len(sources), len(targets))
                for src in sources:
                    self.assertIn(src, node_ids)
                for tgt in targets:
                    self.assertIn(tgt, node_ids)

                tool_names = re.findall(r"(?m)^          tool_name:\s+([a-z0-9_]+)\s*$", raw)
                self.assertGreaterEqual(len(tool_names), 3)
                for tn in tool_names:
                    self.assertIn(tn, self.tool_names, f"Unknown tool_name {tn} in {path.name}")

                provider_ids = re.findall(r"(?m)^          provider_id:\s+([^\s]+)\s*$", raw)
                self.assertEqual(len(provider_ids), len(tool_names))
                for pid in provider_ids:
                    self.assertEqual(pid, "athrunchen/ainestra_multimodal/ainestra_multimodal")

                if yaml is not None:
                    doc = yaml.safe_load(raw)
                    self.assertEqual(doc.get("kind"), "app")
                    self.assertEqual(doc.get("app", {}).get("mode"), "workflow")


if __name__ == "__main__":
    unittest.main()
