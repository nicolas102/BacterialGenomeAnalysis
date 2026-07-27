# modules/assembly.py

import os
import subprocess
import shutil
from .config import cfg_get, get_config, get_resource

class Assembly:
    def __init__(self, args, qc_forward=None, qc_reverse=None, long_reads_type=None):
        self.args = args
        self.qc_forward = qc_forward
        self.qc_reverse = qc_reverse
        self.long_reads_type = long_reads_type  # "nanopore" or "pacbio"
        self.outdir = os.path.join(args.outdir, "assembly")

    def run(self, log_file_path):
        os.makedirs(self.outdir, exist_ok=True)

        raw_assembly = os.path.join(self.outdir, "raw_contigs.fasta")
        final_assembly = os.path.join(self.outdir, f"{self.args.sample}.fasta")
        spades_threads = str(get_resource(self.args, "spades_threads", default=8))
        spades_memory = str(get_resource(self.args, "spades_memory_gb", default=64))
        flye_threads = str(get_resource(self.args, "flye_threads", default=12))
        min_contig_length = str(cfg_get(
            get_config(self.args),
            "assembly",
            "min_contig_length",
            default=1000
        ))

        # Hybrid assembly (short and long reads).
        if self.qc_forward and self.qc_reverse and self.long_reads_type:
            print(f"[Assembly] Running hybrid assembly (SPAdes) for {self.args.sample}...")

            cmd = [
                "spades.py", "--careful", "-t", spades_threads, "-m", spades_memory,
                "--pe1-1", self.qc_forward,
                "--pe1-2", self.qc_reverse,
                "-o", self.outdir
            ]

            if self.long_reads_type == "nanopore":
                cmd.extend(["--nanopore", self.args.nanopore])
            elif self.long_reads_type == "pacbio":
                cmd.extend(["--pacbio", self.args.pacbio])

            assembly_file = os.path.join(self.outdir, "contigs.fasta")

        # Short-read-only assembly.
        elif self.qc_forward and self.qc_reverse and not self.long_reads_type:
            print(f"[Assembly] Running short-read assembly (SPAdes) for {self.args.sample}...")
            cmd = [
                "spades.py", "-t", spades_threads, "--isolate", "-k", "41,49,57,65,77,85,93",
                "--pe1-1", self.qc_forward,
                "--pe1-2", self.qc_reverse,
                "-o", self.outdir
            ]
            assembly_file = os.path.join(self.outdir, "contigs.fasta")

        # Long-read-only assembly.
        elif self.long_reads_type and not (self.qc_forward and self.qc_reverse):
            print(f"[Assembly] Running long-read assembly (Flye) for {self.args.sample}...")

            cmd = [
                "flye",
                "--out-dir", self.outdir,
                "--threads", flye_threads
            ]

            if self.long_reads_type == "nanopore":
                cmd.extend(["--nano-raw", self.args.nanopore])
            elif self.long_reads_type == "pacbio":
                cmd.extend(["--pacbio-raw", self.args.pacbio])

            assembly_file = os.path.join(self.outdir, "assembly.fasta")

        else:
            raise ValueError("[Assembly] Invalid input combination for assembly.")

        # Run the assembler.
        with open(log_file_path, "a") as log_file:
            subprocess.run(cmd, check=True, stdout=log_file, stderr=log_file)

        # Verify the expected assembler output.
        if not os.path.exists(assembly_file):
            raise FileNotFoundError(f"[Assembly] Expected output not found: {assembly_file}")

        # Rename the raw assembly.
        shutil.move(assembly_file, raw_assembly)

        # Filter contigs shorter than 1,000 bp with BBMap reformat.
        print(f"[Assembly] Filtering contigs <1000 bp with BBMap for {self.args.sample}...")
        bbmap_cmd = [
            "reformat.sh",
            f"in={raw_assembly}",
            f"out={final_assembly}",
            f"minlength={min_contig_length}"
        ]
        with open(log_file_path, "a") as log_file:
            subprocess.run(bbmap_cmd, check=True, stdout=log_file, stderr=log_file)

        print(f"[Assembly] Final filtered assembly saved as: {final_assembly}")
        return final_assembly
