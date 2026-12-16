"""Regression tests use temporary files and mock external bioinformatics tools."""
import csv
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from bga_pipeline import main, metrics, resistome
from bga_pipeline.config import DEFAULT_CONFIG
from bga_pipeline.html_report import generate_batch_dashboard
from bga_pipeline.status import LABELS


class ExecutionStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.genome = self.root / "genome.fasta"
        self.genome.write_text(">contig\nACGTACGT\n")
        self.out = self.root / "Test"
        self.args = SimpleNamespace(
            outdir=str(self.out), sample="Test", species="klebsiella",
            genome=str(self.genome), forward=None, reverse=None, nanopore=None, pacbio=None,
            skip_annotation=True, skip_plasmid=True, config_data=DEFAULT_CONFIG,
        )

    def assembly(self):
        dest = self.out / "assembly" / "Test.fasta"
        dest.parent.mkdir(parents=True)
        dest.write_text(self.genome.read_text())
        return dest

    def test_checkm2_isolated_and_database(self):
        assembly = self.assembly()
        db = self.root / "db"
        db.mkdir()
        diamond = db / "reference.dmnd"
        diamond.touch()
        def fake_run(cmd, **kwargs):
            self.assertEqual(cmd[:5], ["conda", "run", "-n", "checkm2_env", "checkm2"])
            self.assertEqual(cmd[cmd.index("--database_path")+1], str(diamond))
            output = Path(cmd[cmd.index("--output-directory")+1])
            output.mkdir()
            (output/"quality_report.tsv").write_text("Name\tCompleteness\tContamination\nTest\t99\t0\n")
        with patch.object(metrics, "get_database_path", return_value=db), patch.object(metrics.subprocess, "run", side_effect=fake_run):
            out = metrics.Metrics(self.args, assembly).run(self.root/"log.txt")
        self.assertTrue(Path(out).is_file())

    def test_kleborate_result_and_failure(self):
        self.assembly()
        def fake_run(cmd, **kwargs):
            self.assertEqual(cmd[:5], ["conda", "run", "-n", "kleborate_env", "kleborate"])
            self.assertIn("-p", cmd)
            self.assertNotIn("--p", cmd)
            out = Path(cmd[cmd.index("-o")+1])
            out.mkdir()
            (out/"klebsiella_pneumo_complex_output.txt").write_text("ST\tresistance_score\tvirulence_score\n11\t0\t0\n")
        with patch.object(resistome.subprocess, "run", side_effect=fake_run):
            result, summary = resistome.run_resistome(self.args)
        self.assertTrue(Path(result).is_file())
        self.assertIn("completed", Path(summary).read_text())
        with patch.object(resistome.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "kleborate")):
            failed, summary = resistome.run_resistome(self.args)
        self.assertIsNone(failed)
        self.assertIn("failed\tNA", Path(summary).read_text())
        self.assertFalse(Path(result).exists())

    def test_failed_modules_visible_in_reports(self):
        def tax(args, log):
            folder = self.out/"taxonomy"
            folder.mkdir()
            summary = folder/"fastani_summary.tsv"
            summary.write_text("Best_Hit\tANI_Best\nKlebsiella\t99.1\n")
            return str(folder/"fastani_results.txt"), str(summary), None
        with patch.object(main.Metrics, "run", return_value=None), patch.object(main.Taxonomy, "run_fastani", side_effect=tax), patch.object(main, "run_resistome", return_value=(None, "summary.tsv")):
            state = main.run_sample(self.args)
        self.assertEqual(state, "warning")
        tsv = self.out/"Test_final_report.tsv"
        with tsv.open() as f:
            row = next(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(row["Status: Genome Quality (CheckM2)"], "failed")
        self.assertEqual(row["Status: Resistome Analysis"], "failed")
        self.assertEqual(row["Status: Virulence Factors"], "not_available")
        self.assertEqual(row["Status: Genome Annotation"], "skipped")
        self.assertEqual(row["Coverage"], "NA")
        html = (self.out/"Test_report.html").read_text()
        for state in ("completed","failed","skipped","not_available"):
            self.assertIn(LABELS[state], html)
        batch = generate_batch_dashboard(self.root, [{"sample":"Test", "outdir":str(self.out), "status":"warning", "error":"partial", "input_type":"Assembly"}])
        self.assertIn(LABELS["warning"], Path(batch).read_text())

if __name__ == "__main__":
    unittest.main()
