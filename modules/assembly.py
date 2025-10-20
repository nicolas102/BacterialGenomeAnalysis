# modules/assembly.py

import os
import subprocess
import shutil

class Assembly:
    def __init__(self, args, qc_forward=None, qc_reverse=None):
        self.args = args
        self.qc_forward = qc_forward
        self.qc_reverse = qc_reverse
        self.outdir = os.path.join(args.outdir, "assembly")

    def run(self, log_file_path):
        os.makedirs(self.outdir, exist_ok=True)

        raw_assembly = os.path.join(self.outdir, "raw_contigs.fasta")
        final_assembly = os.path.join(self.outdir, f"{self.args.sample}.fasta")

        # Caso híbrido (short + long)
        if self.qc_forward and self.qc_reverse and self.args.long_reads:
            print(f"[Assembly] Running hybrid assembly (SPAdes) for {self.args.sample}...")
            cmd = [
                "spades.py", "--careful", "-t", "12", "-m", "64",
                "--pe1-1", self.qc_forward,
                "--pe1-2", self.qc_reverse,
                "--nanopore", self.args.long_reads,
                "-o", self.outdir
            ]
            assembly_file = os.path.join(self.outdir, "contigs.fasta")

        # Caso solo short reads
        elif self.qc_forward and self.qc_reverse and not self.args.long_reads:
            print(f"[Assembly] Running short-read assembly (SPAdes) for {self.args.sample}...")
            cmd = [
                "spades.py", "-t", "8", "--isolate", "-k", "41,49,57,65,77,85,93",
                "--pe1-1", self.qc_forward,
                "--pe1-2", self.qc_reverse,
                "-o", self.outdir
            ]
            assembly_file = os.path.join(self.outdir, "contigs.fasta")

        # Caso solo long reads
        elif self.args.long_reads and not (self.qc_forward and self.qc_reverse):
            print(f"[Assembly] Running long-read assembly (Flye) for {self.args.sample}...")
            cmd = [
                "flye", "--nano-raw", self.args.long_reads,
                "--out-dir", self.outdir,
                "--threads", "12"
            ]
            assembly_file = os.path.join(self.outdir, "assembly.fasta")

        else:
            raise ValueError("[Assembly] Invalid input combination for assembly.")

        # Ejecutar ensamblaje
        with open(log_file_path, "a") as log_file:
            subprocess.run(cmd, check=True, stdout=log_file, stderr=log_file)

        # Verificar salida del ensamblador
        if not os.path.exists(assembly_file):
            raise FileNotFoundError(f"[Assembly] Expected output not found: {assembly_file}")

        # Renombrar ensamblaje bruto
        shutil.move(assembly_file, raw_assembly)

        # Filtrar contigs <1000 pb con BBMap reformat
        print(f"[Assembly] Filtering contigs <1000 bp with BBMap for {self.args.sample}...")
        bbmap_cmd = [
            "reformat.sh",
            f"in={raw_assembly}",
            f"out={final_assembly}",
            "minlength=1000"
        ]
        with open(log_file_path, "a") as log_file:
            subprocess.run(bbmap_cmd, check=True, stdout=log_file, stderr=log_file)

        print(f"[Assembly] Final filtered assembly saved as: {final_assembly}")
        return final_assembly

