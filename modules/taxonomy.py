import os
import subprocess

class Taxonomy:
    def __init__(self):
        pass

    def run_fastani(self, args, log_file_path):
        """
        Ejecuta fastANI para asignación taxonómica usando una base de datos local.
        Guarda los resultados y genera un resumen con el mejor hit y promedio de ANI.
        """

        # === Definir rutas ===
        assembly_file = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
        taxonomy_dir = os.path.join(args.outdir, "taxonomy")
        os.makedirs(taxonomy_dir, exist_ok=True)

        ref_list = os.path.join("data", "db", "fastani_db", "DB_to_fastANI", "DB.id.txt")
        fastani_output = os.path.join(taxonomy_dir, "fastani_results.txt")
        summary_output = os.path.join(taxonomy_dir, "fastani_summary.tsv")

        # === Construir comando ===
        cmd = [
            "fastANI",
            "-q", assembly_file,
            "--rl", ref_list,
            "-o", fastani_output,
            "-t", "8"   # <--- ajustado según el comando funcional
        ]

        # === Ejecutar fastANI ===
        with open(log_file_path, "a") as log_file:
            log_file.write(f"\n[FastANI] Running command: {' '.join(cmd)}\n")
            try:
                subprocess.run(cmd, stdout=log_file, stderr=log_file, check=True)
            except subprocess.CalledProcessError as e:
                log_file.write(f"[FastANI] Error: {e}\n")
                print(f"[Error] FastANI failed. Check log file: {log_file_path}")
                return None, None

        # === Procesar resultados ===
        best_hit = None
        best_identity = -1.0
        total_identity = 0.0
        count = 0

        if not os.path.exists(fastani_output) or os.stat(fastani_output).st_size == 0:
            print("[Taxonomy] No FastANI results found. Skipping summary.")
            with open(summary_output, "w") as outfile:
                outfile.write("Best_Hit\tANI_Best\tANI_Average\tTotal_Hits\n")
                outfile.write("NA\t0.00\t0.00\t0\n")
            return fastani_output, summary_output

        with open(fastani_output, "r") as infile:
            for line in infile:
                parts = line.strip().split("\t")
                if len(parts) >= 3:
                    ref_file = parts[1]
                    identity = float(parts[2])
                    total_identity += identity
                    count += 1
                    if identity > best_identity:
                        best_identity = identity
                        best_hit = os.path.basename(ref_file).replace(".fasta", "")

        avg_identity = total_identity / count if count > 0 else 0

        # === Guardar resumen ===
        with open(summary_output, "w") as outfile:
            outfile.write("Best_Hit\tANI_Best\tANI_Average\tTotal_Hits\n")
            outfile.write(f"{best_hit}\t{best_identity:.2f}\t{avg_identity:.2f}\t{count}\n")

        print(f"[Taxonomy] FastANI summary saved as: {summary_output}")
        return fastani_output, summary_output
