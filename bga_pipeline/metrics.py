import os
import subprocess
from .config import get_resource

class Metrics:
    def __init__(self, args, assembly_fasta):
        self.args = args
        self.assembly_fasta = assembly_fasta
        self.metrics_dir = os.path.join(args.outdir, "metrics")
        self.checkm2_out = os.path.join(self.metrics_dir, "checkm2_output")

    def run(self, log_file_path):
        os.makedirs(self.metrics_dir, exist_ok=True)
        os.makedirs(self.checkm2_out, exist_ok=True)
        checkm2_threads = str(get_resource(self.args, "checkm2_threads", default=8))

        # Crear directorio temporal con symlink al ensamblado
        checkm2_input_dir = os.path.join(self.metrics_dir, "checkm2_input")
        os.makedirs(checkm2_input_dir, exist_ok=True)
        symlink_path = os.path.join(checkm2_input_dir, f"{self.args.sample}.fasta")
        if not os.path.exists(symlink_path):
            os.symlink(os.path.abspath(self.assembly_fasta), symlink_path)

        print(f"[Metrics] Running CheckM2 for {self.args.sample}...")

        try:
            with open(log_file_path, "a") as log_file:
                subprocess.run([
                    "checkm2", "predict",
                    "--threads", checkm2_threads,
                    "--input", checkm2_input_dir,
                    "--output-directory", self.checkm2_out,
                    "--lowmem", "-x", "fasta"  # útil en entornos con poca RAM
                ], check=True, stdout=log_file, stderr=log_file)

            # Archivo principal de salida
            quality_report = os.path.join(self.checkm2_out, "quality_report.tsv")
            if not os.path.exists(quality_report):
                raise FileNotFoundError(f"CheckM2 output file not found: {quality_report}")

            print(f"[Metrics] CheckM2 quality report saved as: {quality_report}")
            return quality_report

        except subprocess.CalledProcessError as e:
            # Error durante ejecución del comando (CheckM falló)
            with open(log_file_path, "a") as log_file:
                log_file.write(f"\n[Metrics ERROR] CheckM2 failed for {self.args.sample}: {str(e)}\n")
            print(f"[Metrics WARNING] CheckM2 failed for {self.args.sample}. Continuing pipeline...")
            return None

        except Exception as e:
            # Cualquier otro error inesperado (e.g. OSError, FileNotFoundError)
            with open(log_file_path, "a") as log_file:
                log_file.write(f"\n[Metrics ERROR] Unexpected error: {str(e)}\n")
            print(f"[Metrics WARNING] Unexpected error in metrics module: {e}. Continuing pipeline...")
            return None
