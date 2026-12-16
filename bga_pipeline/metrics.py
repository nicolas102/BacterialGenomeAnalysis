import csv
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from .config import get_database_path, get_env, get_resource

class Metrics:
    def __init__(self, args, assembly_fasta):
        self.args = args
        self.assembly_fasta = Path(assembly_fasta).resolve()
        self.metrics_dir = Path(args.outdir) / "metrics"
        self.checkm2_out = self.metrics_dir / "checkm2_output"

    def run(self, log_file_path):
        self.metrics_dir.mkdir(parents=True, exist_ok=True)
        # A fresh output directory prevents results from earlier runs
        # from masquerading as successful results for this invocation.
        quality_report = self.checkm2_out / "quality_report.tsv"
        quality_report.unlink(missing_ok=True)
        print(f"[Metrics] Running CheckM2 for {self.args.sample}...")
        try:
            with tempfile.TemporaryDirectory(prefix="checkm2_", dir=self.metrics_dir) as tmp:
                tmp_out = Path(tmp) / "output"
                cmd = [
                    "conda", "run", "-n", get_env(self.args, "checkm2"), "checkm2",
                    "predict", "--threads", str(get_resource(self.args, "checkm2_threads", 8)),
                    "--input", str(self.assembly_fasta), "--output-directory", str(tmp_out),
                    "--lowmem", "-x", "fasta",
                ]
                files = sorted(get_database_path(self.args, "checkm2_db").rglob("*.dmnd"))
                if len(files) == 1:
                    cmd.extend(["--database_path", str(files[0].resolve())])
                elif len(files) > 1:
                    raise ValueError("Multiple CheckM2 DIAMOND databases found; retain only the one compatible with CheckM2 1.1.0 in data/db/checkm2_db")
                with open(log_file_path, "a") as log:
                    log.write(f"\n[Metrics] Running: {cmd!r}\n")
                    log.flush()
                    subprocess.run(cmd, check=True, stdout=log, stderr=log)
                report = tmp_out / "quality_report.tsv"
                with report.open() as f:
                    rows = list(csv.DictReader(f, delimiter="\t"))
                def valid(row):
                    try:
                        return ((row.get("Name") or row.get("Bin Id")) in (self.args.sample, self.assembly_fasta.name)
                                and all(math.isfinite(float(row[key])) for key in ("Completeness", "Contamination")))
                    except (KeyError, TypeError, ValueError):
                        return False
                if not any(valid(r) for r in rows):
                    raise ValueError("CheckM2 report lacks usable quality metrics for this sample")
                shutil.copytree(tmp_out, self.checkm2_out, dirs_exist_ok=True)
            return str(quality_report)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            with open(log_file_path, "a") as log:
                log.write(f"\n[Metrics ERROR] {exc}\n")
            print(f"[Metrics] See {log_file_path} for CheckM2 diagnostics.")
            return None
