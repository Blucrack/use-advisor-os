"""Tests for scripts/advisor.py. Run: python3 -m unittest discover -s tests -v"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOL = os.path.join(ROOT, "scripts", "advisor.py")


def good(**kw):
    f = {
        "claim": "Project X launched 1BR units at AED 1,850 per sqft (asking).",
        "class": "reported_fact",
        "source_url": "https://example.com/project-x",
        "source_name": "Developer site",
        "retrieved_at": "2026-12-19T09:00:00+04:00",
        "published_at": "2026-12-18",
        "confidence": "medium",
        "confidence_reason": "single official page",
        "dedupe_key": "project-x|launch-price-aed-psf|2026-12",
        "value": 1850,
    }
    f.update(kw)
    return f


class AdvisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for d in ("research/property", "reports/daily", "logs", "decisions"):
            os.makedirs(os.path.join(self.tmp, "data", d))
        os.makedirs(os.path.join(self.tmp, "config"))
        shutil.copy(os.path.join(ROOT, "config", "usage-limits.yaml"), os.path.join(self.tmp, "config"))
        open(os.path.join(self.tmp, "data", "decisions", "decisions.md"), "w").close()
        self.env = dict(os.environ, ADVISOR_ROOT=self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_tool(self, *args, stdin=""):
        p = subprocess.run([sys.executable, TOOL, *args], input=stdin, capture_output=True, text=True, env=self.env)
        return p.returncode, json.loads(p.stdout) if p.stdout.strip() else {}

    def add(self, *findings):
        return self.run_tool("finding", "add", "--agent", "property",
                             stdin="\n".join(json.dumps(f) for f in findings))

    def test_add_then_duplicate_then_supersede(self):
        code, out = self.add(good())
        self.assertEqual(code, 0)
        self.assertEqual(out["results"][0]["status"], "added")
        first = out["results"][0]["id"]
        code, out = self.add(good())
        self.assertEqual(out["results"][0]["status"], "duplicate")
        code, out = self.add(good(claim="Project X raised 1BR asking price to AED 1,950 per sqft.", value=1950))
        self.assertEqual(out["results"][0]["status"], "superseded")
        self.assertEqual(out["results"][0]["supersedes"], first)
        code, out = self.run_tool("finding", "validate", "--agent", "property")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["property"]["records"], 2)

    def test_rejects_bad_findings(self):
        cases = [
            good(retrieved_at="2026-12-19T09:00:00Z"),
            good(**{"class": "rumour"}),
            good(source_url=None),
            good(**{"class": "estimate"}),
            good(dedupe_key="Project X price"),
        ]
        for f in cases:
            code, out = self.add(f)
            self.assertEqual(code, 1, f)
            self.assertEqual(out["results"][0]["status"], "rejected")

    def test_estimate_with_calc_and_file_source(self):
        code, out = self.add(good(**{"class": "estimate", "calc": "1850*750", "source_url": None,
                                     "source_file": "data/inputs/models/x.xlsx"}))
        self.assertEqual(code, 0, out)

    def test_run_guards(self):
        code, out = self.run_tool("run", "start")
        self.assertEqual(code, 0)
        rid, report = out["run_id"], out["report"]
        code, out = self.run_tool("run", "start")
        self.assertEqual(code, 3)
        self.assertIn("in progress", out["blocked"])
        self.run_tool("run", "finish", "--run-id", rid, "--status", "complete", "--report", report)
        open(os.path.join(self.tmp, report), "w").write("x")
        code, out = self.run_tool("run", "start")
        self.assertEqual(code, 3)
        self.assertIn("already exists", out["blocked"])
        code, out = self.run_tool("run", "start", "--rerun")
        self.assertEqual(code, 0, out)
        self.assertTrue(out["report"].endswith("-r2.md"))
        self.run_tool("run", "finish", "--run-id", out["run_id"], "--status", "complete")
        code, out = self.run_tool("run", "start", "--rerun")
        self.assertEqual(code, 3)
        self.assertIn("daily run limit", out["blocked"])

    def test_report_check_template_fails_and_good_report_passes(self):
        code, out = self.run_tool("report", "check", os.path.join(ROOT, "templates", "daily-report.md"))
        self.assertEqual(code, 1)
        self.assertIn("unfilled template placeholders remain", out["errors"])
        sections = ["Executive summary", "Most important market developments", "Top property opportunities",
                    "Macro and institutional investment intelligence", "Priority clients and tasks",
                    "Social media opportunities", "Strategic and financial recommendations",
                    "Three highest-priority actions for today", "Missing data, uncertainties and risks",
                    "Reliable source references"]
        body = "# Report\n- **Date**: d\n- **Run ID**: r\n- **Agents completed**: 5/5\n"
        body += "".join(f"\n## {i}. {s}\n- item [FACT]\n" for i, s in enumerate(sections, 1))
        body += "1. Source — https://example.com — retrieved 2026-12-19T09:00+04:00\n"
        path = os.path.join(self.tmp, "r.md")
        open(path, "w").write(body)
        code, out = self.run_tool("report", "check", path)
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
