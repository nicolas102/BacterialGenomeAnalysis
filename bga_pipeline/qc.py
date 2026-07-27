# modules/qc.py

import os
import subprocess
from .config import get_resource

class QualityControl:
    def __init__(self, args):
        self.args = args
        self.outdir = os.path.join(args.outdir, "qc")

    def run(self, log_file_path):
        """
        Ejecuta QC:
        - Short reads (solo o híbrido): aplica Trimmomatic y guarda forward_paired / reverse_paired en qc/.
        - Long reads únicamente o genoma ensamblado: se omite QC.
        """

        if self.args.forward and self.args.reverse:
            os.makedirs(self.outdir, exist_ok=True)

            trimmed_fwd_paired = os.path.join(self.outdir, "forward_paired.fastq.gz")
            trimmed_rev_paired = os.path.join(self.outdir, "reverse_paired.fastq.gz")
            trimmomatic_threads = str(get_resource(self.args, "trimmomatic_threads", default=4))

            adapters = os.path.join(
                os.environ["CONDA_PREFIX"],
                "share",
                "trimmomatic-0.40-0",
                "adapters",
                "TruSeq3-PE.fa"
            )

            trimmomatic_cmd = [
                "trimmomatic", "PE", "-phred33", "-threads", trimmomatic_threads,
                self.args.forward, self.args.reverse,
                trimmed_fwd_paired,
                os.path.join(self.outdir, "forward_unpaired.fastq.gz"),
                trimmed_rev_paired,
                os.path.join(self.outdir, "reverse_unpaired.fastq.gz"),
                f"ILLUMINACLIP:{adapters}:2:30:10",
                "LEADING:3", "TRAILING:3", "SLIDINGWINDOW:4:15", "MINLEN:36"
            ]

            print(f"[QC] Running Trimmomatic for {self.args.sample}...")
            with open(log_file_path, "a") as log_file:
                subprocess.run(trimmomatic_cmd, check=True, stdout=log_file, stderr=log_file)

            # Remove unpaired reads.
            for f in ["forward_unpaired.fastq.gz", "reverse_unpaired.fastq.gz"]:
                path = os.path.join(self.outdir, f)
                if os.path.exists(path):
                    os.remove(path)

            print(f"[QC] Results saved in: {self.outdir}")
            return trimmed_fwd_paired, trimmed_rev_paired

        else:
            print(f"[QC] No Illumina short reads provided for {self.args.sample}. Skipping QC...")
            return None, None
