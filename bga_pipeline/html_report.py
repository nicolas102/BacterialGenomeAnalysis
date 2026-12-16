# modules/html_report.py

import os
import json
import csv
from io import StringIO
from collections import Counter
from datetime import datetime

import pandas as pd
from .dashboard_view import render_dashboard, render_individual
from .status import LABELS, status_label

# =========================================================
# Shared constants (used by both the single-sample report
# and the multi-sample batch dashboard)
# =========================================================

ALLOWED_RESISTOME_CLASSES = {
    "AMINOCOUMARIN", "AMINOGLYCOSIDE", "AMINOGLYCOSIDE/BETA-LACTAM/QUINOLONE", "AMINOGLYCOSIDE/LINCOSAMIDE/MACROLIDE/PLEUROMUTILIN/TETRACYCLINE",
    "AMINOGLYCOSIDE/PHENICOL", "AMINOGLYCOSIDE/QUINOLONE", "ARSENIC", "AVILAMYCIN", "AZABICYCLOALKANE", "BACITRACIN",

    "BETA-LACTAM", "BETA-LACTAM/MACROLIDE/TETRACYCLINE", "BETA-LACTAM/PHENICOL/QUINOLONE",
    "BETA-LACTAM/PHENICOL/QUINOLONE/TETRACYCLINE", "BETA-LACTAM/QUINOLONE/TETRACYCLINE",
    "BETA-LACTAM/RIFAMYCIN", "BETA-LACTAM/TETRACYCLINE", "BLEOMYCIN", "CADMIUM", "CADMIUM/COBALT/NICKEL",

    "CADMIUM/LEAD/ZINC", "CHROMATE", "COLISTIN", "COPPER", "COPPER/GOLD", "COPPER/NICKEL", "COPPER/SILVER",
    "EDEINE", "EFFLUX", "FLUORIDE", "FOSFOMYCIN", "FOSMIDOMYCIN", "FUSIDIC ACID", "GLYCOPEPTIDE", "GLYCOPEPTIDE/LIPOPEPTIDE", "GOLD", "INTIMIN", "IONOPHORE", "ISONIAZID/TRICLOSAN",
    "LINCOSAMIDE", "LINCOSAMIDE/MACROLIDE", "LINCOSAMIDE/MACROLIDE/STREPTOGRAMIN", "LINCOSAMIDE/OXAZOLIDINONE",
    "LINCOSAMIDE/OXAZOLIDINONE/PHENICOL/PLEUROMUTILIN/STREPTOGRAMIN", "LINCOSAMIDE/PLEUROMUTILIN",
    "LINCOSAMIDE/PLEUROMUTILIN/STREPTOGRAMIN", "LINCOSAMIDE/STREPTOGRAMIN", "LIPOPEPTIDE", "LIPOPEPTIDE/RIFAMYCIN", "MACROLIDE",

    "MACROLIDE/OXAZOLIDINONE", "MACROLIDE/OXAZOLIDINONE/PHENICOL", "MACROLIDE/PHENICOL", "MACROLIDE/STREPTOGRAMIN",
    "MACROLIDE/STREPTOTHRICIN", "MERCURY", "MULTIDRUG", "MUPIROCIN", "NICKEL", "NITROFURAN",

    "NITROIMIDAZOLE", "OXAZOLIDINONE", "OXAZOLIDINONE/PHENICOL", "PHENICOL", "PHENICOL/QUINOLONE",
    "PHENICOL/QUINOLONE/TRIMETHOPRIM", "PLEUROMUTILIN", "POLYKETIDE", "QUATERNARY AMMONIUM", "QUINOLONE",

    "QUINOLONE/TRICLOSAN", "RIFAMYCIN", "SILVER", "SPIROPYRIMIDINETRIONE", "STREPTOGRAMIN",
    "STREPTOTHRICIN", "STX1", "STX2", "SULFONAMIDE", "TELLURIUM", "TETRACENOMYCIN", "TETRACYCLINE", "THIOSTREPTON",
    "TRICLOSAN", "TRIMETHOPRIM", "TRIMETHOPRIM-SULFAMETHOXAZOLE", "TUBERACTINOMYCIN"
}


def get_input_type(args):
    """Return the sequencing/input strategy shown in the sample overview."""
    if args.genome:
        return "Assembled genome"
    if args.forward and args.reverse and args.nanopore:
        return "Hybrid reads (Illumina + ONT)"
    if args.forward and args.reverse and args.pacbio:
        return "Hybrid reads (Illumina + PacBio)"
    if args.forward and args.reverse:
        return "Short reads (Illumina)"
    if args.nanopore:
        return "Long reads (ONT)"
    if args.pacbio:
        return "Long reads (PacBio)"
    return "Unknown"


def _safe_float(value, default=None):
    try:
        f = float(value)
        return f
    except (TypeError, ValueError):
        return default


def generate_html_reports(args, tsv_file, module_status):
    """
    Generate a dashboard-style HTML report with a side panel, switchable
    light/dark mode, and dynamic tabbed content.
    """
    module_status = dict(module_status or {})
    df = pd.read_csv(tsv_file, sep="\t")
    row = df.iloc[0].to_dict()

    # Read the input file from the TSV "File" column.
    input_file_tsv = row.get("File", args.genome)

    # ===============================
    # MOB-typer (Plasmid context)
    # ===============================
    mob_context = {
        "Mash nearest neighbor": "NA",
        "Mash distance": "NA",
        "MOB primary clusters": "NA",
        "Predicted host range": "NA",
        "Associated PMIDs": "NA"
    }

    mobtyper_file = os.path.join(args.outdir, "plasmids", "mob_recon", "mobtyper_results.txt")

    if module_status.get("Plasmid Analysis") == "completed" and os.path.exists(mobtyper_file):
        try:
            df_mob = pd.read_csv(mobtyper_file, sep="\t")

            # Keep valid entries only.
            df_mob = df_mob[df_mob["primary_cluster_id"].notna()]
            df_mob = df_mob[df_mob["primary_cluster_id"] != "-"]

            if not df_mob.empty:
                # MOB primary clusters.
                mob_context["MOB primary clusters"] = "; ".join(
                    sorted(df_mob["primary_cluster_id"].unique())
                )

                # Mash nearest neighbor.
                nn = df_mob["mash_nearest_neighbor"].dropna()
                nn = nn[nn != "-"]
                if not nn.empty:
                    mob_context["Mash nearest neighbor"] = "; ".join(sorted(nn.unique()))

                # Minimum Mash distance.
                dist = pd.to_numeric(
                    df_mob["mash_neighbor_distance"], errors="coerce"
                ).dropna()
                if not dist.empty:
                    mob_context["Mash distance"] = f"{dist.min():.4f}"

                # Predicted host range.
                host = df_mob["predicted_host_range_overall_name"].dropna()
                host = host[host != "-"]
                if not host.empty:
                    mob_context["Predicted host range"] = "; ".join(sorted(host.unique()))

                # Associated PMIDs.
                pmids = set()
                for x in df_mob["associated_pmid(s)"].dropna():
                    if x != "-":
                        for p in str(x).split(","):
                            pmids.add(p.strip())
                if pmids:
                    mob_context["Associated PMIDs"] = "; ".join(sorted(pmids))

        except Exception as e:
            print(f"[HTML WARNING] Error parsing mobtyper_results.txt: {e}")

    row.update(mob_context)

    # =========================================
    # Consistent inference of module status.
    # =========================================

    if args.species.lower() in ["pseudomonas", "generic"]:

        resistome_fields = [
            k for k in row.keys()
            if k.upper() in ALLOWED_RESISTOME_CLASSES
               and row.get(k) not in ["NA", "", None, 0, "0"]
        ]
    else:
        resistome_fields = [
            k for k in row.keys()
            if not k.startswith("Status: ") and any(x in k.lower() for x in [
                "resistance", "bla", "amr", "acquired", "mutation", "class"
            ])
        ]
    module_status = dict(module_status or {})
    module_status.pop("Sample Overview", None)
    for key in ("Assembly Metrics", "Genome Quality (CheckM2)", "Taxonomic Assignment",
                "Genome Annotation", "Plasmid Analysis", "Resistome Analysis", "Virulence Factors"):
        module_status.setdefault(key, row.get(f"Status: {key}", "not_available"))
    module_status = {key: value if value in LABELS else "not_available" for key, value in module_status.items()}

    # ===============================
    # Dynamic MLST fields.
    # ===============================

    mlst_gene_fields = sorted(
        [
            k for k in row.keys()
            if k.lower() in [
            "gapa", "infb", "mdh", "pgi", "phoe", "rpob", "tonb"
        ] or k.lower().startswith("gene")
        ],
        key=lambda x: (
            0 if x.lower().startswith("gene") else 1,
            int(x[4:]) if x.lower().startswith("gene") and x[4:].isdigit() else x
        )
    )

    # Report sections.
    sections = {
        "Sample Overview": ["Sample", "Input File", "Species mode", "Module Status"],
        "Assembly Metrics": ["Genome Size", "Contigs", "Mean length", "Longest", "Shortest", "N50", "Coverage"],
        "Genome Quality (CheckM2)": ["Completeness", "Contamination"],
        "Taxonomic Assignment": ["Taxonomy", "ANI", "ST", "MLST profile", *mlst_gene_fields],
        "Genome Annotation": ["CDSs", "pseudogenes", "hypotheticals", "rRNAs", "tRNAs", "tmRNAs", "ncRNAs", "repeat_Region", "CRISPR", "sORFs", "gaps", "oriCs", "oriVs", "oriTs"],
        "Plasmid Analysis": ["Plasmid count", "Plasmid total size (bp)", "Plasmid mobility", "Plasmid replicons", "Plasmid relaxases", "Plasmid MPF types", "Any circular plasmid", "Mash nearest neighbor", "Mash distance", "MOB primary clusters", "Predicted host range", "Associated PMIDs"],
        "Resistome Analysis": resistome_fields,
        "Virulence Factors": [k for k in row.keys() if not k.startswith("Status: ") and any(x in k.lower() for x in ["virul", "clb", "iuc", "iro", "rmp", "colibactin", "aerobactin"])],
    }

    if args.skip_plasmid:
        sections["Plasmid Analysis"] = []

    if args.skip_annotation:
        sections["Genome Annotation"] = []

    for k in sections:
        sections[k] = [x for x in sections[k] if x in row or x in ["Sample", "Input File", "Species mode", "Module Status"]]

    module_status["Genome Annotation"] = (
        "skipped" if args.skip_annotation else module_status.get("Genome Annotation", "warning")
    )

    module_status["Plasmid Analysis"] = (
        "skipped" if args.skip_plasmid else module_status.get("Plasmid Analysis", "warning")
    )

    # Module statuses do not include the Sample Overview section.
    module_status_filtered = module_status

    is_klebsiella = args.species and args.species.lower() == "klebsiella"

    # =========================================
    # Virulence table by category (Non-Klebsiella)
    # =========================================
    virulence_by_category = []

    if not is_klebsiella:
        for k, v in row.items():
            if k.startswith("Virulence_") and not k.endswith("_count"):
                category = k.replace("Virulence_", "")
                count_key = f"{k}_count"

                genes = v if v not in ["NA", "", None] else "—"
                count = row.get(count_key, 0)

                if count not in ["NA", 0, "0", None]:
                    virulence_by_category.append({
                        "category": category,
                        "count": count,
                        "genes": genes
                    })

    html_content = render_individual(
        sample=args.sample,
        species=args.species,
        input_file=input_file_tsv,  # Read from the TSV report.
        input_type=get_input_type(args),
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        row=row,
        sections=sections,
        module_status_filtered=module_status_filtered,
        status_labels=LABELS,
        virulence_by_category=virulence_by_category,
        is_klebsiella=is_klebsiella,
    )

    html_out = os.path.join(args.outdir, f"{args.sample}_report.html")
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"[HTML] MultiQC-like report generated successfully: {html_out}")


# =========================================================
# Multi-sample batch dashboard
# =========================================================

def _has_result(value):
    """Return True only for values that represent a detected biological result."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    return str(value).strip().lower() not in {"", "na", "n/a", "fail", "none", "null", "0", "0.0", "-"}


def _extract_resistome_hits(d, species_mode):
    """Extract resistome hits using the output schema for each species mode."""
    hits = set()
    species_mode = str(species_mode).lower()
    for k, v in d.items():
        if not _has_result(v):
            continue
        ku = str(k).upper()
        kl = str(k).lower()
        if species_mode == "klebsiella":
            is_resistance_field = (
                kl.endswith("_acquired")
                or kl.endswith("_mutations")
                or kl in {"bla_chr", "resistance_score"}
            )
        else:
            is_resistance_field = ku in ALLOWED_RESISTOME_CLASSES
        if is_resistance_field:
            hits.add(k)
    return hits


def _extract_virulence_hits(d, species_mode):
    """Extract virulence categories according to Kleborate or VFDB output."""
    hits = {}
    species_mode = str(species_mode).lower()
    if species_mode == "klebsiella":
        kleborate_categories = ("Colibactin", "Aerobactin", "Salmochelin", "RmpADC")
        for category in kleborate_categories:
            if _has_result(d.get(category)):
                hits[category] = 1
        return hits

    for k, v in d.items():
        if not str(k).startswith("Virulence_") or str(k).endswith("_count"):
            continue
        count_key = f"{k}_count"
        count = _safe_float(d.get(count_key), 0) or 0
        if count > 0:
            hits[k.replace("Virulence_", "")] = int(count)
    return hits


def compile_final_report_tsv_content(report_paths_by_species):
    """Compile source final-report TSVs in memory without using dashboard summary data."""
    compiled_content = {}
    for species, report_paths in report_paths_by_species.items():
        headers = []
        records = []
        for report_path in report_paths:
            with open(report_path, newline="", encoding="utf-8-sig") as handle:
                reader = csv.DictReader(handle, delimiter="\t")
                for header in reader.fieldnames or []:
                    if header not in headers:
                        headers.append(header)
                records.extend(reader)

        if records:
            output = StringIO(newline="")
            writer = csv.DictWriter(output, fieldnames=headers, delimiter="\t", extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
            compiled_content[species] = output.getvalue()
    return compiled_content


def generate_batch_dashboard(parent_outdir, batch_results):
    """
    Generate a comparative multi-sample dashboard with side navigation, KPI
    cards, quality rings, comparative charts, and an interactive sample table.
    """

    # -------------------------------------------------
    # 1. Collect per-sample data.
    # -------------------------------------------------
    rows = []
    resistome_by_species = {species: Counter() for species in ("klebsiella", "pseudomonas", "generic")}
    virulence_by_species = {species: Counter() for species in ("klebsiella", "pseudomonas", "generic")}
    taxonomy_by_species = {species: Counter() for species in ("klebsiella", "pseudomonas", "generic")}
    st_by_species = {species: Counter() for species in ("klebsiella", "pseudomonas", "generic")}
    final_report_paths_by_species = {species: [] for species in ("klebsiella", "pseudomonas", "generic")}

    for result in sorted(batch_results, key=lambda x: x["sample"]):
        row = {
            "Sample": result["sample"],
            "Status": result["status"],
            "Module": "NA",
            "Input type": result["input_type"],
            "Error": result["error"] or "—",
            "Report": result.get("report_link") if "report_tsv" in result else (
                result.get("report_link") or f"{result['sample']}/{result['sample']}_report.html"
            ),
        }

        metrics = ["Genome Size", "Contigs", "N50", "Completeness", "Contamination",
                   "Taxonomy", "ANI", "ST", "Plasmid count"]
        for m in metrics:
            row[m] = "NA"
        row["Resistome hits"] = "NA"
        row["Virulence hits"] = "NA"

        report_tsv = result.get("report_tsv") or os.path.join(
            result["outdir"], f"{result['sample']}_final_report.tsv"
        )

        if result["status"] in ("completed", "warning") and os.path.isfile(report_tsv):
            try:
                df = pd.read_csv(report_tsv, sep="\t")
                d = df.iloc[0].to_dict()

                for m in metrics:
                    row[m] = d.get(m, "NA")

                species_mode = str(d.get("Module", "generic")).lower()
                row["Module"] = species_mode
                if species_mode not in resistome_by_species:
                    species_mode = "generic"
                final_report_paths_by_species[species_mode].append(report_tsv)
                resistome_hits = _extract_resistome_hits(d, species_mode)
                virulence_hits = _extract_virulence_hits(d, species_mode)

                failed_states = ("failed", "warning", "not_available")
                module_states = [v for k, v in d.items() if k.startswith("Status: ")]
                if any(v in failed_states for v in module_states):
                    row["Status"] = "warning"
                    if row["Error"] == "—":
                        row["Error"] = "; ".join(f"{k[8:]}: {v}" for k, v in d.items() if k.startswith("Status: ") and v in failed_states)
                row["Resistome hits"] = len(resistome_hits) if d.get("Status: Resistome Analysis") not in failed_states else "NA"
                row["Virulence hits"] = sum(virulence_hits.values()) if d.get("Status: Virulence Factors") not in failed_states else "NA"

                resistome_by_species[species_mode].update(resistome_hits)
                virulence_by_species[species_mode].update(virulence_hits.keys())

                taxonomy = d.get("Taxonomy")
                if taxonomy not in ("NA", "", None):
                    taxonomy_by_species[species_mode][str(taxonomy)] += 1

                st = d.get("ST")
                if st not in ("NA", "", None):
                    st_by_species[species_mode][str(st)] += 1

            except Exception as e:
                row["Status"] = "warning"
                row["Error"] = f"Could not read final TSV: {e}"

        rows.append(row)

    # -------------------------------------------------
    # 2. Overall KPIs.
    # -------------------------------------------------
    total = len(rows)
    completed = sum(1 for r in rows if r["Status"] == "completed")
    failed = sum(1 for r in rows if r["Status"] == "failed")
    warning = sum(1 for r in rows if r["Status"] == "warning")

    n50_values = [v for r in rows if r["Status"] == "completed" for v in [_safe_float(r.get("N50"))] if v and v > 0]
    completeness_values = [v for r in rows if r["Status"] == "completed" for v in [_safe_float(r.get("Completeness"))] if v is not None and v > 0]
    contamination_values = [v for r in rows if r["Status"] == "completed" for v in [_safe_float(r.get("Contamination"))] if v is not None and v >= 0]

    avg_n50 = sum(n50_values) / len(n50_values) if n50_values else 0
    avg_n50_fmt = f"{avg_n50:,.0f}"
    avg_completeness = sum(completeness_values) / len(completeness_values) if completeness_values else 0
    avg_contamination = sum(contamination_values) / len(contamination_values) if contamination_values else 0
    success_rate = (completed / total * 100) if total else 0

    # -------------------------------------------------
    # 3. Chart data.
    # -------------------------------------------------
    completed_rows = [r for r in rows if r["Status"] == "completed"]

    status_counts = {"Completed": completed, "Failed": failed, "Warning": warning}

    def chart_groups(counters):
        return [
            {
                "id": species,
                "label": species.capitalize(),
                "labels": [field for field, _ in counter.most_common(10)],
                "values": [count for _, count in counter.most_common(10)],
            }
            for species, counter in counters.items()
            if counter
        ]

    resistome_groups = chart_groups(resistome_by_species)
    virulence_groups = chart_groups(virulence_by_species)

    assembly_groups = []
    taxonomy_groups = []
    for species in ("klebsiella", "pseudomonas", "generic"):
        species_rows = [row for row in completed_rows if row["Module"] == species]
        if not species_rows:
            continue
        scatter_data = []
        for row in species_rows:
            completeness = _safe_float(row.get("Completeness"))
            contamination = _safe_float(row.get("Contamination"))
            if completeness is not None and completeness > 0 and contamination is not None and contamination >= 0:
                scatter_data.append({"x": contamination, "y": completeness, "sample": row["Sample"]})
        assembly_groups.append({
            "id": species,
            "label": species.capitalize(),
            "labels": [row["Sample"] for row in species_rows],
            "n50": [_safe_float(row.get("N50"), 0) for row in species_rows],
            "genome_size": [_safe_float(row.get("Genome Size"), 0) for row in species_rows],
            "scatter": scatter_data,
            "st": st_by_species[species].most_common(8),
        })
        taxonomy_groups.append({
            "id": species,
            "label": species.capitalize(),
            "taxa": taxonomy_by_species[species].most_common(8),
            "st": st_by_species[species].most_common(8),
        })

    # -------------------------------------------------
    # 4. Render the dashboard.
    # -------------------------------------------------
    os.makedirs(parent_outdir, exist_ok=True)
    compiled_tsv_content_by_species = compile_final_report_tsv_content(
        final_report_paths_by_species
    )
    html_out = os.path.join(str(parent_outdir), "bga_multi_sample_dashboard.html")

    with open(html_out, "w", encoding="utf-8") as f:
        f.write(render_dashboard(
            batch_name=os.path.basename(os.path.abspath(parent_outdir)),
            rows=rows,
            columns=["Sample", "Status", "Module", "Input type", "Genome Size", "Contigs", "N50",
                     "Completeness", "Contamination", "Taxonomy", "ANI", "ST",
                     "Plasmid count", "Resistome hits", "Virulence hits", "Error", "Report"],
            total=total,
            completed=completed,
            failed=failed,
            warning=warning,
            success_rate=success_rate,
            avg_n50=avg_n50,
            avg_n50_fmt=avg_n50_fmt,
            avg_completeness=avg_completeness,
            avg_contamination=avg_contamination,
            status_counts=status_counts,
            status_labels=LABELS,
            assembly_groups=assembly_groups,
            taxonomy_groups=taxonomy_groups,
            resistome_groups=resistome_groups,
            virulence_groups=virulence_groups,
            compiled_tsv_content_by_species=compiled_tsv_content_by_species,
            date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        ))

    print(f"[Dashboard] Generated: {html_out}")
    return html_out
