# modules/qc.py

import os
import subprocess

class QualityControl:
    def __init__(self, args):
        self.args = args
        self.outdir = os.path.join(args.outdir, "qc")

    def run(self, log_file_path):
        """
        Ejecuta QC:
        - Short reads (solo o híbrido): aplica Trimmomatic y guarda forward_paired / reverse_paired en qc/.
        - Long reads únicamente: se omite QC y no se crea la carpeta qc/.
        """
        if self.args.forward and self.args.reverse:
            os.makedirs(self.outdir, exist_ok=True)

            trimmed_fwd_paired = os.path.join(self.outdir, "forward_paired.fastq.gz")
            trimmed_rev_paired = os.path.join(self.outdir, "reverse_paired.fastq.gz")

            adapters = os.path.join(
                os.environ["CONDA_PREFIX"],
                "share",
                "trimmomatic-0.40-0",
                "adapters",
                "TruSeq3-PE.fa"
            )

            trimmomatic_cmd = [
                "trimmomatic", "PE", "-phred33", "-threads", "4",
                self.args.forward, self.args.reverse,
                os.path.join(self.outdir, "forward_paired.fastq.gz"),
                os.path.join(self.outdir, "forward_unpaired.fastq.gz"),
                os.path.join(self.outdir, "reverse_paired.fastq.gz"),
                os.path.join(self.outdir, "reverse_unpaired.fastq.gz"),
                f"ILLUMINACLIP:{adapters}:2:30:10",
                "LEADING:3", "TRAILING:3", "SLIDINGWINDOW:4:15", "MINLEN:36"
            ]

            print(f"[QC] Running Trimmomatic for {self.args.sample}...")
            with open(log_file_path, "a") as log_file:
                subprocess.run(trimmomatic_cmd, check=True, stdout=log_file, stderr=log_file)

            # Borramos los unpaired, solo dejamos los paired
            for f in ["forward_unpaired.fastq.gz", "reverse_unpaired.fastq.gz"]:
                path = os.path.join(self.outdir, f)
                if os.path.exists(path):
                    os.remove(path)

            print(f"[QC] Results saved in: {self.outdir}")
            return trimmed_fwd_paired, trimmed_rev_paired

        elif self.args.long_reads:
            print(f"[QC] Only long reads provided for {self.args.sample}. Skipping QC...")
            return None, None

        else:
            raise ValueError("[QC] No valid reads provided. Use --forward/--reverse and/or --long_reads.")
