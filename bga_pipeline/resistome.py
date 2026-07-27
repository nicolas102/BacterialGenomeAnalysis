# modules/resistome.py

import os
import subprocess
from .config import get_database_path, get_resource

def get_latest_amrfinder_db(base_path):
    """
    Retorna la ruta a la base de datos AMRFinderPlus más reciente
    cuyo nombre inicie por '20'.
    """
    if not os.path.exists(base_path):
        raise FileNotFoundError(
            f"[Resistome] Directorio de bases AMRFinder no encontrado: {base_path}"
        )

    candidates = [
        d for d in os.listdir(base_path)
        if d.startswith("20") and os.path.isdir(os.path.join(base_path, d))
    ]

    if not candidates:
        raise FileNotFoundError(
            f"[Resistome] No se encontraron bases AMRFinder válidas en: {base_path}"
        )

    # Lexicographic ordering works because the format is YYYY-MM-DD.X.
    latest_db = sorted(candidates)[-1]

    return os.path.join(base_path, latest_db)

def run_resistome(args):
    """
    Ejecuta el análisis del resistoma dependiendo del género tomado desde --species:
    - Klebsiella: Kleborate
    - Pseudomonas: AMRFinderPlus con nucleótidos y opción -O Pseudomonas_aeruginosa
    - Otros géneros (generic): AMRFinderPlus con nucleótidos (sin -O)
    """

    # Define paths.
    assembly_file = os.path.join(args.outdir, "assembly", f"{args.sample}.fasta")

    annotation_fna = os.path.join(args.outdir, "annotation", f"{args.sample}.fna")
    use_annotation = os.path.exists(annotation_fna)

    resistome_dir = os.path.join(args.outdir, "resistome")
    os.makedirs(resistome_dir, exist_ok=True)

    log_file_path = os.path.join(resistome_dir, f"{args.sample}_resistome.log")
    summary_file = os.path.join(resistome_dir, "resistome_summary.tsv")

    # Verify that the assembly and optional annotation exist.
    if not os.path.exists(assembly_file):
        raise FileNotFoundError(f"[Resistome] No se encontró el archivo ensamblado: {assembly_file}")

    # Determine the species mode.
    genus = args.species.split()[0].lower() if args.species else "generic"

    # Kleborate does not use AMRFinderPlus. Looking up this database for a
    # Klebsiella run made an otherwise valid Kleborate-only installation fail.
    amr_db_path = None
    amrfinder_threads = None
    if genus != "klebsiella":
        amr_db_root = str(get_database_path(args, "bakta", "amrfinderplus-db"))
        amr_db_path = get_latest_amrfinder_db(amr_db_root)
        amrfinder_threads = str(get_resource(args, "amrfinder_threads", default=8))

    # Initialize execution metadata.
    tool_used = ""
    output_file = ""
    result_status = "Failed"

    # Select the tool according to the species mode.
    with open(log_file_path, "a") as log:
        if genus == "klebsiella":
            print(f"[Resistome] Ejecutando Kleborate para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_kleborate.txt")
            tool_used = "Kleborate"

            cmd = [
                "kleborate",
                "-a", assembly_file,
                "--outdir", resistome_dir,
                "--p", "kpsc",
                "--trim_headers"
            ]

        elif genus == "pseudomonas":
            print(f"[Resistome] Ejecutando AMRFinderPlus (Pseudomonas mode) para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-n", assembly_file,
                "-O", "Pseudomonas_aeruginosa",
                "-o", output_file,
                "--threads", amrfinder_threads,
                "-d", amr_db_path
            ]

            if use_annotation:
                cmd.extend(["-a", "bakta"])

        else:
            print(f"[Resistome] Ejecutando AMRFinderPlus (generic mode) para {args.sample}...")
            output_file = os.path.join(resistome_dir, f"{args.sample}_amrfinder.txt")
            tool_used = "AMRFinderPlus"

            cmd = [
                "amrfinder",
                "-n", assembly_file,
                "-o", output_file,
                "--threads", amrfinder_threads,
                "-d", amr_db_path
            ]

            if use_annotation:
                cmd.extend(["-a", "bakta"])

        # Run the command and write logs.
        log.write(f"\n[Resistome] Running command: {' '.join(cmd)}\n")
        try:
            subprocess.run(cmd, stdout=log, stderr=log, check=True)
            result_status = "Success"
        except subprocess.CalledProcessError as e:
            log.write(f"[Resistome] Error: {e}\n")
            print(f"[Error] {tool_used} failed. Revisa el log: {log_file_path}")

    # Write the execution summary.
    with open(summary_file, "a") as summary:
        if not os.path.exists(summary_file) or os.path.getsize(summary_file) == 0:
            summary.write("Sample\tTool\tStatus\tResult_File\n")
        summary.write(f"{args.sample}\t{tool_used}\t{result_status}\t{os.path.basename(output_file)}\n")

    print(f"[Resistome] {tool_used} finalizado. Resultados en: {output_file}")
    print(f"[Resistome] Resumen guardado en: {summary_file}")

    return output_file, summary_file
