# modules/resistome.py

import os
import subprocess

def run_resistome(args):
    """
    Ejecuta el análisis del resistoma dependiendo del género tomado desde --species:
    - Klebsiella: Kleborate
    - Pseudomonas: AMRFinderPlus con proteínas y opción -O Pseudomonas_aeruginosa
    - Otros géneros (generic): AMRFinderPlus con proteínas (sin -O)
    """

    # === Definir rutas ===
    assembly_file = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")
    annotation_dir = os.path.join(args.outdir, "annotation")
    protein_faa = os.path.join(annotation_dir, f"{args.sample}.faa")

    resistome_dir = os.path.join(args.outdir, "resistome")
    os.makedirs(resistome_dir, exist_ok=True)

    log_file_path = os.path.join(resistome_dir, f"{args.sample}_resistome.log")
    summary_file = os.path.join(resistome_dir, "resistome_summary.tsv")

    # === Verificar existencia del ensamblado ===
    if not os.path.exists(assembly_file):
        raise FileNotFoundError(f"[Resistome] No se encontró el archivo ensamblado: {assembly_file}")

    # === Verificar archivo .faa (necesario para AMRFinder protein mode) ===
    if not os.path.exists(protein_faa):
        raise FileNotFoundError(f"[Resistome] No se encontró el archivo de proteínas (.faa): {protein_faa}")

    # === Extraer género ===
    genus = args.species.split()[0].lower() if args.species else "generic"

    # === Inicializar variables ===
    tool_used = ""
    output_file = ""
    result_status = "Failed"

    # === Ejecutar herramienta según género ===
    with open(log_file_path, "a") as log:
        if genus == "klebsiella":
            print(f"[Resistome] Ejecutando Kleborate para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_kleborate.txt")
            tool_used = "Kleborate"

            cmd = [
                "kleborate",
                "-a", assembly_file,
                "--outdir", resistome_dir,   # CORREGIDO
                "--p", "kpsc",
                "--trim_headers"
            ]

        elif genus == "pseudomonas":
            print(f"[Resistome] Ejecutando AMRFinderPlus (Pseudomonas mode) para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder_pseudomonas.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-p", protein_faa,
                "-O", "Pseudomonas_aeruginosa",
                "-a", "bakta",
                "-o", output_file,
                "--threads", "8"
            ]

        else:
            print(f"[Resistome] Ejecutando AMRFinderPlus (generic protein mode) para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder_generic.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-p", protein_faa,
                "-a", "bakta",
                "-o", output_file,
                "--threads", "8"
            ]

        # === Ejecutar comando y registrar logs ===
        log.write(f"\n[Resistome] Running command: {' '.join(cmd)}\n")
        try:
            subprocess.run(cmd, stdout=log, stderr=log, check=True)
            result_status = "Success"
        except subprocess.CalledProcessError as e:
            log.write(f"[Resistome] Error: {e}\n")
            print(f"[Error] {tool_used} failed. Check log file: {log_file_path}")

    # === Crear resumen de ejecución ===
    with open(summary_file, "a") as summary:
        if os.path.getsize(summary_file) == 0:  # Si está vacío, escribe cabecera
            summary.write("Sample\tTool\tStatus\tResult_File\n")
        summary.write(f"{args.sample}\t{tool_used}\t{result_status}\t{os.path.basename(output_file)}\n")

    print(f"[Resistome] {tool_used} finalizado. Resultados en: {output_file}")
    print(f"[Resistome] Resumen guardado en: {summary_file}")

    return output_file, summary_file
