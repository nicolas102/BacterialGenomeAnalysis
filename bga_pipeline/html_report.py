# modules/html_report.py

import os
import json
import csv
from io import StringIO
from collections import Counter
from datetime import datetime

import pandas as pd
from jinja2 import Template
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

    # Individual-report HTML template.
    html_template = Template("""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BGA Report – {{ sample }}</title>
  <link rel="stylesheet" href="https://cdn.datatables.net/1.13.4/css/jquery.dataTables.min.css">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
  <script src="https://code.jquery.com/jquery-3.5.1.js"></script>
  <script src="https://cdn.datatables.net/1.13.4/js/jquery.dataTables.min.js"></script>
  <style>
    :root {
      --bg: #0a0f1c;
      --panel: #101828;
      --panel-2: #0d1420;
      --border: #1e2a3d;
      --text: #e7edf6;
      --text-dim: #8a97ac;
      --accent: #2dd4ce;
      --accent-2: #8b7cf6;
      --bg-color: var(--bg);
      --sidebar-bg: var(--panel-2);
      --text-color: var(--text);
      --accent-color: var(--accent);
      --table-bg: var(--panel);
      --border-color: var(--border);
    }
    body.light-theme {
      --bg: #f4f7fb;
      --panel: #ffffff;
      --panel-2: #eef3f9;
      --border: #d4deea;
      --text: #172033;
      --text-dim: #5b6b82;
      --bg-color: var(--bg);
      --sidebar-bg: var(--panel-2);
      --text-color: var(--text);
      --accent-color: var(--accent);
      --table-bg: var(--panel);
      --border-color: var(--border);
    }
    body {
      font-family: 'Inter', system-ui, sans-serif;
      margin: 0;
      background-color: var(--bg-color);
      color: var(--text-color);
      display: flex;
      height: 100vh;
      transition: 0.3s;
    }

    /* Sidebar */
    .sidebar {
      width: 270px;
      background-color: var(--sidebar-bg);
      padding: 20px;
      box-shadow: 2px 0 8px rgba(0,0,0,0.3);
      display: flex;
      flex-direction: column;
      align-items: center;
      transition: 0.3s;
    }
    .sidebar h2 {
      color: var(--accent-color);
      font-family: 'Space Grotesk', sans-serif;
      font-size: 20px;
      text-align: center;
      margin-bottom: 8px;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 6px;
    }
    .info-block {
      font-size: 13px;
      margin-bottom: 15px;
      line-height: 1.5em;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 10px;
      width: 100%;
    }
    .info-block strong { color: var(--accent-color); }

    .tab {
      background: none;
      border: none;
      color: var(--text-color);
      text-align: left;
      padding: 10px;
      margin: 3px 0;
      font-size: 15px;
      cursor: pointer;
      border-radius: 6px;
      width: 100%;
      transition: 0.3s;
    }
    .tab:hover {
      background-color: rgba(108,140,255,0.1);
      color: var(--accent-color);
    }
    .tab.active {
      background-color: var(--accent-color);
      color: #fff;
      font-weight: bold;
    }

    /* Content */
    .content {
      flex-grow: 1;
      padding: 30px;
      overflow-y: auto;
      transition: 0.3s;
    }
    h1, h2 { color: var(--accent-color); margin-top: 0; font-family: 'Space Grotesk', sans-serif; }

    table {
      border-collapse: collapse;
      width: 100%;
      margin-top: 10px;
      border-radius: 6px;
      overflow: hidden;
      background-color: var(--table-bg);
    }
    th {
      background-color: var(--accent-color);
      color: white;
      padding: 10px;
    }
    td {
      border: 1px solid var(--border-color);
      padding: 8px;
    }
    tr:nth-child(even) { background-color: rgba(255,255,255,0.05); }
    tr:hover { background-color: rgba(255,255,255,0.1); }

    .status-dot { font-size: 16px; margin-right: 6px; }
    a { color: var(--accent-color); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .dataTables_wrapper .dataTables_length, .dataTables_wrapper .dataTables_filter,
    .dataTables_wrapper .dataTables_info, .dataTables_wrapper .dataTables_paginate {
      color: var(--text-dim) !important;
    }
    .dataTables_wrapper .dataTables_filter input {
      background: var(--panel-2); border: 1px solid var(--border); border-radius: 6px;
      color: var(--text); padding: 4px 8px;
    }
    .dataTables_wrapper .dataTables_paginate .paginate_button { color: var(--text-dim) !important; }
    .dataTables_wrapper .dataTables_paginate .paginate_button.current {
      background: var(--accent) !important; color: #04211f !important; border-radius: 6px;
    }

    /* Toggle Switch */
    .toggle-container {
      position: absolute;
      top: 15px;
      right: 25px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .switch {
      position: relative;
      display: inline-block;
      width: 50px;
      height: 26px;
    }
    .switch input { display: none; }
    .slider {
      position: absolute;
      cursor: pointer;
      background-color: #ccc;
      border-radius: 26px;
      top: 0; left: 0; right: 0; bottom: 0;
      transition: 0.4s;
    }
    .slider:before {
      position: absolute;
      content: "";
      height: 20px;
      width: 20px;
      left: 3px;
      bottom: 3px;
      background-color: white;
      transition: 0.4s;
      border-radius: 50%;
    }
    input:checked + .slider { background-color: var(--accent-color); }
    input:checked + .slider:before { transform: translateX(24px); }
  """ + _REPORT_STYLE + r"""</style>
</head>

<body class="dark-mode">
  <div class="toggle-container">
    <span>🌙</span>
    <label class="switch">
      <input type="checkbox" id="theme-toggle">
      <span class="slider"></span>
    </label>
    <span>☀️</span>
  </div>

  <div class="sidebar">
    <h2>BGA Report</h2>
    <div class="info-block">
      <strong>Generated on:</strong> {{ date }}<br>
      <strong>Species mode:</strong> {{ species }}<br>
      <strong>Input file:</strong> {{ input_file }}
    </div>

    {% for section in sections.keys() %}
      <button class="tab" onclick="openSection(this, '{{ section|replace(' ', '_') }}')">{{ section }}</button>
    {% endfor %}
  </div>

  <div class="content">
    {% for section, fields in sections.items() %}
      <div id="{{ section|replace(' ', '_') }}" class="section" style="display: none;">
        <h2>{{ section }}</h2>

        {% if section == "Sample Overview" %}
          <table>
            <tr><th>Sample</th><td>{{ sample }}</td></tr>
            <tr><th>Input File</th><td>{{ input_file }}</td></tr>
            <tr><th>Input type</th><td>{{ input_type }}</td></tr>
            <tr><th>Species mode</th><td>{{ species }}</td></tr>
          </table>

          <h3>Module Status</h3>
          <p>Execution status is independent of the number of genes or plasmids detected.</p>
          <table>
            <thead><tr><th>Module</th><th>Status</th></tr></thead>
            <tbody>
              {% for module, status in module_status_filtered.items() %}
                <tr>
                  <td>{{ module }}</td>
                  <td>{{ status_labels.get(status, status_labels["not_available"]) }}</td>
                </tr>
              {% endfor %}
            </tbody>
          </table>
        {% elif module_status_filtered.get(section) in ["failed", "not_available", "skipped"] %}
          <p><em>{{ status_labels[module_status_filtered[section]] }} — no results available for this run.</em></p>
        {% elif section == "Virulence Factors" and not is_klebsiella %}
      {% if virulence_by_category %}
        <table class="display">
          <thead>
            <tr>
              <th>Virulence category</th>
              <th>Matches</th>
              <th>Related genes</th>
            </tr>
          </thead>
          <tbody>
            {% for v in virulence_by_category %}
              <tr>
                <td>{{ v.category }}</td>
                <td>{{ v.count }}</td>
                <td style="word-break: break-word;">{{ v.genes }}</td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
      {% else %}
        <p><em>No virulence factors detected.</em></p>
      {% endif %}
  
        {% elif fields %}
          <table id="{{ section|replace(' ', '_') }}_table" class="display">
            <thead><tr><th>Field</th><th>Value</th></tr></thead>
            <tbody>
              {% for f in fields %}
                <tr><td>{{ f }}</td><td>{{ row[f] }}</td></tr>
              {% endfor %}
            </tbody>
          </table>
        
        {% else %}
          {% if section == "Genome Annotation" and module_status_filtered["Genome Annotation"] == "skipped" %}
            <p><em>This analysis was skipped by the user (--skip_annotation).</em></p>
          {% elif section == "Plasmid Analysis" and module_status_filtered["Plasmid Analysis"] == "skipped" %}
            <p><em>This analysis was skipped by the user (--skip_plasmid).</em></p>
          {% else %}
            <p><em>{% if section == "Resistome Analysis" and module_status_filtered.get(section) == "completed" %}No resistance hits reported.{% else %}No data available for this section.{% endif %}</em></p>
          {% endif %}
        {% endif %}
     </div>
    {% endfor %}
  </div>

  <script>
    const tabs = document.querySelectorAll('.tab');
    const sections = document.querySelectorAll('.section');
    const toggle = document.getElementById('theme-toggle');

    function openSection(button, sectionId) {
      sections.forEach(s => s.style.display = 'none');
      document.getElementById(sectionId).style.display = 'block';
      tabs.forEach(t => t.classList.remove('active'));
      button.classList.add('active');
    }

    document.addEventListener('DOMContentLoaded', function() {
      const savedTheme = localStorage.getItem('bga-dashboard-theme') || 'dark';
      document.body.classList.toggle('light-theme', savedTheme === 'light');
      toggle.checked = savedTheme === 'light';

      if (tabs.length > 0) {
        tabs[0].classList.add('active');
        sections[0].style.display = 'block';
      }
      $('table.display').DataTable();
    });

    toggle.addEventListener('change', () => {
      const mode = toggle.checked ? 'light' : 'dark';
      document.body.classList.toggle('light-theme', mode === 'light');
      localStorage.setItem('bga-dashboard-theme', mode);
    });
  </script>
</body>
</html>
""")

    html_content = html_template.render(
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
    template = Template(_BATCH_DASHBOARD_TEMPLATE)
    os.makedirs(parent_outdir, exist_ok=True)
    compiled_tsv_content_by_species = compile_final_report_tsv_content(
        final_report_paths_by_species
    )
    html_out = os.path.join(str(parent_outdir), "bga_multi_sample_dashboard.html")

    with open(html_out, "w", encoding="utf-8") as f:
        f.write(template.render(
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


_REPORT_STYLE = r"""
/* BGA Pages palette. Embedded so exported reports stay self-contained. */
:root,body {
  --bg:#233036; --panel:#333f45; --panel-2:#2a373d; --border:#52646a;
  --text:#f6faf8; --text-dim:#c3d1ce; --accent:#b2df38; --accent-2:#d5ef85;
}
body.light-theme,body.light-mode,body:has(> .summary) {
  --bg:#f0f5ef; --panel:white; --panel-2:#e7eee8; --border:#ccd9d4;
  --text:#213239; --text-dim:#516169; --accent:#496818; --accent-2:#40620b;
}
body,body.light-theme,body.light-mode {
  --bg-color:var(--bg); --sidebar-bg:#333f45; --text-color:var(--text);
  --accent-color:var(--accent); --table-bg:var(--panel); --border-color:var(--border);
  background:var(--bg); color:var(--text); font-family:"Segoe UI",system-ui,sans-serif;
}
.sidebar {
  --accent:#b2df38; --accent-color:#b2df38; --text:#fff; --text-color:#fff;
  --text-dim:#d5e0df; --border:#58696e; --border-color:#58696e;
  background:#333f45; color:white; overflow-y:auto; overflow-wrap:anywhere; flex-shrink:0;
}
.sidebar h2,.brand .name,.topbar h1,.content h2,.panel h3,h1,h3 {
  font-family:"Segoe UI",system-ui,sans-serif; letter-spacing:-.025em;
}
.sidebar h2,.info-block strong {color:#b2df38}
.brand .mark,.tab.active,.navtab.active,input:checked + .slider {
  background:#b2df38; color:#213239; box-shadow:none;
}
.navtab.active .dot {background:#213239}
.tab:not(.active):hover,.navtab:not(.active):hover {background:#435259;color:white}
.main,.content,.panel {min-width:0}
.content,.section,.panel {overflow-x:auto}
.topbar,.summary {flex-wrap:wrap;gap:12px}
.card,.panel,.kpi {background:var(--panel);border:1px solid var(--border);border-radius:14px;box-shadow:none}
.card {border-top:4px solid #b2df38}
body > h1,.content h2,.content h3,.topbar h1 {color:var(--text)}
body > h1,.content h2 {border-left:5px solid #b2df38;padding-left:14px}
body > .meta {color:var(--text-dim)}
a,a:hover {color:var(--accent)}
table {background:var(--panel);color:var(--text);box-shadow:none}
table th,table.dataTable thead th {background-color:#333f45;color:white;border-color:#53666b}
table td {border-color:var(--border)}
tbody tr:nth-child(even) {background-color:var(--panel-2)}
tbody tr:hover {background-color:rgba(154,189,70,.15)}
.dataTables_wrapper .dataTables_paginate .paginate_button.current {
  background:#b2df38!important;color:#213239!important;
}
:focus-visible {outline:3px solid var(--accent);outline-offset:2px}
@media(max-width:800px) {
  body {display:block;height:auto;overflow:auto;margin:0}
  body:has(> .summary) {padding:16px}
  .sidebar {position:static;width:100%;height:auto;max-height:45vh;box-sizing:border-box;padding:16px}
  .main,.content {width:100%;box-sizing:border-box;padding:16px;max-height:none;height:auto}
  .grid-2,.grid-3,.kpi-grid {grid-template-columns:minmax(0,1fr)}
  .topbar h1,body > h1 {font-size:24px;overflow-wrap:anywhere}
}
"""


_BATCH_DASHBOARD_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BGA · Multi-Sample Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.4/css/jquery.dataTables.min.css">
<script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
<script src="https://cdn.datatables.net/1.13.4/js/jquery.dataTables.min.js"></script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#0a0f1c;
    --panel:#101828;
    --panel-2:#0d1420;
    --border:#1e2a3d;
    --text:#e7edf6;
    --text-dim:#8a97ac;
    --accent:#2dd4ce;
    --accent-2:#8b7cf6;
    --ok:#34d399;
    --warn:#fbbf24;
    --fail:#f87171;
    --skip:#5b6b82;
  }
  body.light-theme{
    --bg:#f4f7fb;
    --panel:#ffffff;
    --panel-2:#eef3f9;
    --border:#d4deea;
    --text:#172033;
    --text-dim:#5b6b82;
  }
  *{box-sizing:border-box;}
  body{
    margin:0; display:flex; min-height:100vh;
    background:
      radial-gradient(1200px 500px at 90% -10%, rgba(45,212,206,.08), transparent 60%),
      radial-gradient(900px 500px at 0% 0%, rgba(139,124,246,.08), transparent 55%),
      var(--bg);
    color:var(--text);
    font-family:'Inter', system-ui, sans-serif;
  }
  ::selection{ background: rgba(45,212,206,.35); }

  /* ---------- Sidebar ---------- */
  .sidebar{
    width:250px; flex-shrink:0; background:var(--panel-2);
    border-right:1px solid var(--border);
    padding:26px 18px; position:sticky; top:0; height:100vh;
    display:flex; flex-direction:column; gap:4px;
  }
  .brand{
    display:flex; align-items:center; gap:10px; margin-bottom:26px; padding:0 8px;
  }
  .brand .mark{
    width:34px; height:34px; border-radius:9px;
    background:linear-gradient(135deg, var(--accent), var(--accent-2));
    display:flex; align-items:center; justify-content:center;
    font-family:'JetBrains Mono'; font-weight:700; color:#04211f; font-size:14px;
  }
  .brand .name{ font-family:'Space Grotesk'; font-weight:700; font-size:17px; letter-spacing:.2px;}
  .brand .sub{ font-size:11px; color:var(--text-dim); font-family:'JetBrains Mono'; }

  .navlabel{ font-size:11px; text-transform:uppercase; letter-spacing:.08em; color:var(--text-dim); margin:16px 10px 6px; }
  .navtab{
    background:none; border:none; color:var(--text-dim); text-align:left;
    padding:10px 12px; border-radius:8px; font-size:14px; cursor:pointer;
    display:flex; align-items:center; gap:10px; width:100%; transition:.15s;
    font-family:'Inter';
  }
  .navtab .dot{ width:6px; height:6px; border-radius:50%; background:var(--text-dim); flex-shrink:0; }
  .navtab:hover{ background:rgba(255,255,255,.04); color:var(--text); }
  .navtab.active{ background:rgba(45,212,206,.12); color:var(--accent); font-weight:600; }
  .navtab.active .dot{ background:var(--accent); }

  .sidebar-foot{ margin-top:auto; font-size:11px; color:var(--text-dim); padding:10px 10px 0; border-top:1px solid var(--border); font-family:'JetBrains Mono'; }

  /* ---------- Main ---------- */
  .main{ flex:1; padding:30px 36px 60px; max-width:1500px; }
  .topbar{ display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:26px; }
  .topbar h1{ font-family:'Space Grotesk'; font-size:26px; margin:0 0 4px; letter-spacing:.2px; }
  .topbar .meta{ color:var(--text-dim); font-size:13px; }
  .topbar .meta b{ color:var(--text); font-family:'JetBrains Mono'; font-weight:500; }
  .theme-toggle{ background:var(--panel); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:9px 12px; cursor:pointer; font:500 12px 'Inter'; }
  .theme-toggle:hover{ border-color:var(--accent); color:var(--accent); }

  .section{ display:none; }
  .section.active{ display:block; }

  /* ---------- KPI cards ---------- */
  .kpi-grid{ display:grid; grid-template-columns:repeat(6, 1fr); gap:16px; margin-bottom:24px; }
  @media (max-width: 1200px){ .kpi-grid{ grid-template-columns:repeat(3, 1fr);} }
  .kpi{
    background:var(--panel); border:1px solid var(--border); border-radius:14px;
    padding:18px 18px 16px; position:relative; overflow:hidden;
  }
  .kpi::before{
    content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--accent-color, var(--accent));
  }
  .kpi.completed{ --accent-color: var(--ok); }
  .kpi.failed{ --accent-color: var(--fail); }
  .kpi.warning{ --accent-color: var(--warn); }
  .kpi .label{ font-size:11.5px; text-transform:uppercase; letter-spacing:.06em; color:var(--text-dim); }
  .kpi .value{ font-family:'JetBrains Mono'; font-size:26px; font-weight:600; margin-top:8px; }
  .kpi .sub{ font-size:12px; color:var(--text-dim); margin-top:4px; }

  /* ---------- Panels / charts ---------- */
  .grid-2{ display:grid; grid-template-columns:1.1fr .9fr; gap:20px; margin-bottom:20px; }
  .grid-3{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:20px; margin-bottom:20px; }
  @media (max-width: 1100px){ .grid-2, .grid-3{ grid-template-columns:1fr; } }

  .panel{
    background:var(--panel); border:1px solid var(--border); border-radius:16px; padding:20px 20px 12px;
  }
  .panel h3{ font-family:'Space Grotesk'; font-size:15px; margin:0 0 2px; font-weight:600; }
  .panel .panel-sub{ font-size:12px; color:var(--text-dim); margin-bottom:14px; }
  .panel canvas{ max-height:260px; }

  /* Quality rings */
  .rings-wrap{ display:flex; align-items:center; gap:20px; }
  .rings-legend{ display:flex; flex-direction:column; gap:12px; font-size:13px; }
  .rings-legend .row{ display:flex; align-items:center; gap:8px; }
  .rings-legend .swatch{ width:10px; height:10px; border-radius:3px; }
  .rings-legend .num{ font-family:'JetBrains Mono'; margin-left:auto; padding-left:14px; font-weight:600; }

  /* Taxonomy bubbles */
  .bubble-grid{ display:flex; flex-wrap:wrap; gap:14px; }
  .bubble{
    display:flex; align-items:center; gap:12px; background:var(--panel-2);
    border:1px solid var(--border); border-radius:12px; padding:10px 14px; flex:1 1 220px;
  }
  .bubble .ring{
    width:44px; height:44px; border-radius:50%; flex-shrink:0;
    display:flex; align-items:center; justify-content:center;
    font-family:'JetBrains Mono'; font-weight:600; font-size:13px;
    background:conic-gradient(var(--accent) calc(var(--pct)*1%), rgba(255,255,255,.06) 0);
  }
  .bubble .ring span{ background:var(--panel-2); width:33px; height:33px; border-radius:50%; display:flex; align-items:center; justify-content:center; }
  .bubble .tx-name{ font-size:12.5px; line-height:1.3; }
  .bubble .tx-count{ color:var(--text-dim); font-size:11.5px; font-family:'JetBrains Mono'; }

  /* Table */
  .table-wrap{ background:var(--panel); border:1px solid var(--border); border-radius:16px; padding:18px 18px 10px; overflow-x:auto; }
  table.dataTable{ width:100% !important; border-collapse:collapse; font-size:13px; }
  table.dataTable thead th{ background:var(--panel-2); color:var(--text-dim); text-transform:uppercase; font-size:11px; letter-spacing:.05em; font-weight:600; border-bottom:1px solid var(--border) !important; padding:10px 8px; }
  table.dataTable tbody td{ padding:9px 8px; border-bottom:1px solid var(--border); color:var(--text); font-family:'JetBrains Mono'; font-size:12.5px; }
  table.dataTable tbody tr:hover{ background:rgba(255,255,255,.03); }
  .badge{ display:inline-block; padding:3px 10px; border-radius:20px; font-size:11px; font-weight:600; text-transform:capitalize; font-family:'Inter'; }
  .badge.completed{ background:rgba(52,211,153,.14); color:var(--ok); }
  .badge.failed{ background:rgba(248,113,113,.14); color:var(--fail); }
  .badge.warning{ background:rgba(251,191,36,.14); color:var(--warn); }
  .badge.skipped{ background:rgba(91,107,130,.18); color:var(--skip); }
  a{ color:var(--accent); text-decoration:none; }
  a:hover{ text-decoration:underline; }

  .dataTables_wrapper .dataTables_length, .dataTables_wrapper .dataTables_filter,
  .dataTables_wrapper .dataTables_info, .dataTables_wrapper .dataTables_paginate{
    color:var(--text-dim) !important; font-size:12.5px;
  }
  .dataTables_wrapper .dataTables_filter input{
    background:var(--panel-2); border:1px solid var(--border); border-radius:6px; color:var(--text); padding:4px 8px;
  }
  .dataTables_wrapper .dataTables_paginate .paginate_button{ color:var(--text-dim) !important; }
  .dataTables_wrapper .dataTables_paginate .paginate_button.current{ background:var(--accent) !important; color:#04211f !important; border-radius:6px; }
  .quick-filters{ display:flex; flex-wrap:wrap; gap:10px; margin:0 0 16px; }
  .quick-filters input, .quick-filters select{ background:var(--panel-2); color:var(--text); border:1px solid var(--border); border-radius:7px; padding:8px 10px; font:13px 'Inter'; }
  .quick-filters input{ min-width:250px; }
  .quick-filters button{ background:var(--accent); color:#04211f; border:0; border-radius:7px; padding:8px 12px; font:600 13px 'Inter'; cursor:pointer; }
  .quick-filters button:disabled{ background:var(--border); color:var(--text-dim); cursor:not-allowed; }
  .empty-chart{ color:var(--text-dim); font-size:13px; }
""" + _REPORT_STYLE + r"""</style>
</head>
<body>

  <div class="sidebar">
    <div class="brand">
      <div class="mark">BGA</div>
      <div>
        <div class="name">BGA Suite</div>
        <div class="sub">multi-sample dashboard</div>
      </div>
    </div>

    <div class="navlabel">Navigate</div>
    <button class="navtab active" onclick="openTab(this,'sec-overview')"><span class="dot"></span>Overview</button>
    <button class="navtab" onclick="openTab(this,'sec-assembly')"><span class="dot"></span>Assembly &amp; QC</button>
    <button class="navtab" onclick="openTab(this,'sec-taxonomy')"><span class="dot"></span>Taxonomy</button>
    <button class="navtab" onclick="openTab(this,'sec-resistome')"><span class="dot"></span>Resistome</button>
    <button class="navtab" onclick="openTab(this,'sec-virulence')"><span class="dot"></span>Virulence</button>
    <button class="navtab" onclick="openTab(this,'sec-samples')"><span class="dot"></span>All Samples</button>

    <div class="sidebar-foot">Generated<br>{{ date }}</div>
  </div>

  <div class="main">
    <div class="topbar">
      <div>
        <h1>Batch Genome Analysis</h1>
        <div class="meta"><b>{{ total }}</b> samples processed · run {{ date }}</div>
      </div>
      <button id="themeToggle" class="theme-toggle" type="button" aria-label="Cambiar tema">☀ Light mode</button>
    </div>

    <!-- ============ OVERVIEW ============ -->
    <div id="sec-overview" class="section active">
      <div class="kpi-grid">
        <div class="kpi"><div class="label">Total samples</div><div class="value">{{ total }}</div><div class="sub">in this run</div></div>
        <div class="kpi completed"><div class="label">Completed</div><div class="value">{{ completed }}</div><div class="sub">{{ "%.0f"|format(success_rate) }}% success rate</div></div>
        <div class="kpi failed"><div class="label">Failed</div><div class="value">{{ failed }}</div><div class="sub">need review</div></div>
        <div class="kpi warning"><div class="label">Warnings</div><div class="value">{{ warning }}</div><div class="sub">partial evidence</div></div>
        <div class="kpi"><div class="label">Avg N50</div><div class="value">{{ avg_n50_fmt }}</div><div class="sub">bp</div></div>
        <div class="kpi"><div class="label">Avg completeness</div><div class="value">{{ "%.1f"|format(avg_completeness) }}%</div><div class="sub">CheckM2</div></div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <h3>Genome quality overview</h3>
          <div class="panel-sub">Average completeness, contamination and pipeline success across all completed samples</div>
          <div class="rings-wrap">
            <svg width="180" height="180" viewBox="0 0 180 180">
              <circle cx="90" cy="90" r="78" fill="none" stroke="#1e2a3d" stroke-width="14"/>
              <circle cx="90" cy="90" r="78" fill="none" stroke="#2dd4ce" stroke-width="14"
                stroke-linecap="round" transform="rotate(-90 90 90)"
                stroke-dasharray="{{ "%.1f"|format(avg_completeness/100*2*3.14159*78) }} 1000"/>
              <circle cx="90" cy="90" r="58" fill="none" stroke="#1e2a3d" stroke-width="14"/>
              <circle cx="90" cy="90" r="58" fill="none" stroke="#8b7cf6" stroke-width="14"
                stroke-linecap="round" transform="rotate(-90 90 90)"
                stroke-dasharray="{{ "%.1f"|format(success_rate/100*2*3.14159*58) }} 1000"/>
              <circle cx="90" cy="90" r="38" fill="none" stroke="#1e2a3d" stroke-width="14"/>
              <circle cx="90" cy="90" r="38" fill="none" stroke="#fbbf24" stroke-width="14"
                stroke-linecap="round" transform="rotate(-90 90 90)"
                stroke-dasharray="{{ "%.1f"|format((100-avg_contamination if avg_contamination <= 100 else 0)/100*2*3.14159*38) }} 1000"/>
              <text x="90" y="85" text-anchor="middle" fill="#e7edf6" font-family="JetBrains Mono" font-size="20" font-weight="600">{{ "%.0f"|format(avg_completeness) }}%</text>
              <text x="90" y="102" text-anchor="middle" fill="#8a97ac" font-family="Inter" font-size="10">completeness</text>
            </svg>
            <div class="rings-legend">
              <div class="row"><span class="swatch" style="background:#2dd4ce"></span>Avg completeness<span class="num">{{ "%.1f"|format(avg_completeness) }}%</span></div>
              <div class="row"><span class="swatch" style="background:#8b7cf6"></span>Pipeline success<span class="num">{{ "%.1f"|format(success_rate) }}%</span></div>
              <div class="row"><span class="swatch" style="background:#fbbf24"></span>Avg contamination<span class="num">{{ "%.1f"|format(avg_contamination) }}%</span></div>
            </div>
          </div>
        </div>

        <div class="panel">
          <h3>Run status</h3>
          <div class="panel-sub">Outcome across all samples in this batch</div>
          <canvas id="statusChart"></canvas>
        </div>
      </div>
    </div>

    <!-- ============ ASSEMBLY & QC ============ -->
    <div id="sec-assembly" class="section">
      {% for group in assembly_groups %}
      <h2 style="font:600 19px 'Space Grotesk'; margin:0 0 12px; color:var(--accent);">{{ group.label }}</h2>
      <div class="grid-2">
        <div class="panel">
          <h3>N50 by sample</h3>
          <div class="panel-sub">Contiguity comparison across completed samples</div>
          <canvas id="n50Chart-{{ group.id }}"></canvas>
        </div>
        <div class="panel">
          <h3>Genome size by sample</h3>
          <div class="panel-sub">Assembly span (bp)</div>
          <canvas id="genomeSizeChart-{{ group.id }}"></canvas>
        </div>
      </div>
      <div class="grid-2">
        <div class="panel">
          <h3>Completeness vs. contamination</h3>
          <div class="panel-sub">CheckM2 quality per sample — lower right is ideal</div>
          <canvas id="scatterChart-{{ group.id }}"></canvas>
        </div>
        <div class="panel">
          <h3>Sequence types (ST)</h3>
          <div class="panel-sub">Most frequent MLST sequence types in this batch</div>
          <div class="bubble-grid">
            {% for st, n in group.st %}
              <div class="bubble">
                <div class="ring" style="--pct: {{ (n/total*100) if total else 0 }}"><span>{{ n }}</span></div>
                <div><div class="tx-name">ST {{ st }}</div><div class="tx-count">{{ n }} sample{{ 's' if n != 1 else '' }}</div></div>
              </div>
            {% else %}
              <p style="color:var(--text-dim); font-size:13px;">No ST data available.</p>
            {% endfor %}
          </div>
        </div>
      </div>
      {% endfor %}
    </div>

    <!-- ============ TAXONOMY ============ -->
    <div id="sec-taxonomy" class="section">
      {% for group in taxonomy_groups %}
      <div class="panel">
        <h3>{{ group.label }} taxonomy</h3>
        <div class="panel-sub">Taxonomic assignments within {{ group.label }} samples</div>
        <div class="bubble-grid">
          {% for tax, n in group.taxa %}
            <div class="bubble">
              <div class="ring" style="--pct: {{ (n/total*100) if total else 0 }}"><span>{{ n }}</span></div>
              <div><div class="tx-name">{{ tax }}</div><div class="tx-count">{{ n }} sample{{ 's' if n != 1 else '' }}</div></div>
            </div>
          {% else %}
            <p style="color:var(--text-dim); font-size:13px;">No taxonomy data available.</p>
          {% endfor %}
        </div>
      </div>
      {% else %}<p class="empty-chart">No completed samples are available for taxonomy comparison.</p>{% endfor %}
    </div>

    <!-- ============ RESISTOME ============ -->
    <div id="sec-resistome" class="section">
      {% for group in resistome_groups %}
      <div class="panel" style="margin-bottom:20px;">
        <h3>{{ group.label }} resistome</h3>
        <div class="panel-sub">Detected resistance classes/markers for {{ group.label }} samples only</div>
        <canvas id="resistomeChart-{{ group.id }}"></canvas>
      </div>
      {% else %}<p class="empty-chart">No resistome hits were detected in completed samples.</p>{% endfor %}
    </div>

    <!-- ============ VIRULENCE ============ -->
    <div id="sec-virulence" class="section">
      {% for group in virulence_groups %}
      <div class="panel" style="margin-bottom:20px;">
        <h3>{{ group.label }} virulence</h3>
        <div class="panel-sub">Detected virulence categories for {{ group.label }} samples only</div>
        <canvas id="virulenceChart-{{ group.id }}"></canvas>
      </div>
      {% else %}<p class="empty-chart">No virulence hits were detected in completed samples.</p>{% endfor %}
    </div>

    <!-- ============ SAMPLES TABLE ============ -->
    <div id="sec-samples" class="section">
      <div class="table-wrap">
        <h3 style="margin:2px 0 14px;">All samples</h3>
        <div class="quick-filters">
          <input id="sampleFilter" type="search" placeholder="Filter by sample name">
          <select id="speciesFilter"><option value="">All species modes</option><option value="klebsiella">Klebsiella</option><option value="pseudomonas">Pseudomonas</option><option value="generic">Generic</option></select>
          <button id="downloadCompiledTsv" type="button" disabled>Download selected species TSV</button>
        </div>
        <table id="samplesTable" class="display">
          <thead>
            <tr>{% for col in columns %}<th>{{ col }}</th>{% endfor %}</tr>
          </thead>
          <tbody>
            {% for row in rows %}
            <tr>
              {% for col in columns %}
                <td>
                  {% if col == 'Status' %}
                    <span class="badge {{ row[col].lower() }}">{{ status_labels.get(row[col], status_labels["not_available"]) }}</span>
                  {% elif col == 'Report' and row['Status'] != 'failed' and row['Report'] %}
                    <a href="{{ row[col] }}" target="_blank">View report</a>
                  {% elif col == 'Report' %}
                    Not available
                  {% else %}
                    {{ row.get(col, 'NA') }}
                  {% endif %}
                </td>
              {% endfor %}
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>

  </div>

<script>
  const CHART_TEXT = '#8a97ac';
  const CHART_GRID = 'rgba(255,255,255,.05)';
  Chart.defaults.color = CHART_TEXT;
  Chart.defaults.font.family = "'Inter', sans-serif";

  function openTab(btn, id){
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
    document.getElementById(id).classList.add('active');
    document.querySelectorAll('.navtab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
  }

  document.addEventListener('DOMContentLoaded', function(){
    const samplesTable = $('#samplesTable').DataTable({ pageLength: 10, order: [[0,'asc']], columnDefs:[{targets:-1, orderable:false}] });
    const themeToggle = document.getElementById('themeToggle');
    function setTheme(theme){
      document.body.classList.toggle('light-theme', theme === 'light');
      themeToggle.textContent = theme === 'light' ? '🌙 Dark mode' : '☀ Light mode';
      localStorage.setItem('bga-dashboard-theme', theme);
    }
    setTheme(localStorage.getItem('bga-dashboard-theme') || 'dark');
    themeToggle.addEventListener('click', () => setTheme(document.body.classList.contains('light-theme') ? 'dark' : 'light'));

    document.getElementById('sampleFilter').addEventListener('input', function(){
      samplesTable.column(0).search(this.value).draw();
    });
    document.getElementById('speciesFilter').addEventListener('change', function(){
      samplesTable.column(2).search(this.value ? '^' + this.value + '$' : '', true, false).draw();
      updateDownloadButton();
    });

    const statusData = {{ status_counts|tojson }};
    const assemblyGroups = {{ assembly_groups|tojson }};
    const resistomeGroups = {{ resistome_groups|tojson }};
    const virulenceGroups = {{ virulence_groups|tojson }};
    const compiledTsvContentBySpecies = {{ compiled_tsv_content_by_species|tojson }};
    const speciesFilter = document.getElementById('speciesFilter');
    const downloadCompiledTsv = document.getElementById('downloadCompiledTsv');

    function updateDownloadButton(){
      const species = speciesFilter.value;
      downloadCompiledTsv.disabled = !species || !compiledTsvContentBySpecies[species];
    }
    downloadCompiledTsv.addEventListener('click', function(){
      const species = speciesFilter.value;
      const content = compiledTsvContentBySpecies[species];
      if (!content) return;
      // Excel uses this directive to preserve tab-delimited columns regardless
      // of the operating system's regional list-separator setting.
      const excelReadyContent = 'sep=\t\r\n' + content.replace(/\r?\n/g, '\r\n');
      const reportUrl = URL.createObjectURL(new Blob(['\ufeff' + excelReadyContent], {type:'text/tab-separated-values;charset=utf-8'}));
      const link = document.createElement('a');
      link.href = reportUrl;
      link.download = 'bga_' + species + '_compiled_final_reports.tsv';
      link.click();
      URL.revokeObjectURL(reportUrl);
    });
    updateDownloadButton();

    assemblyGroups.forEach(group => {
      new Chart(document.getElementById('n50Chart-' + group.id), {
        type: 'bar', data: { labels: group.labels, datasets: [{ label:'N50 (bp)', data: group.n50, backgroundColor:'#2dd4ce', borderRadius:5 }] },
        options: { plugins:{legend:{display:false}}, scales:{ y:{ beginAtZero:true, grid:{color:CHART_GRID} }, x:{ grid:{display:false} } } }
      });
      new Chart(document.getElementById('genomeSizeChart-' + group.id), {
        type: 'bar', data: { labels: group.labels, datasets: [{ label:'Genome size (bp)', data: group.genome_size, backgroundColor:'#8b7cf6', borderRadius:5 }] },
        options: { plugins:{legend:{display:false}}, scales:{ y:{ beginAtZero:true, grid:{color:CHART_GRID} }, x:{ grid:{display:false} } } }
      });
      new Chart(document.getElementById('scatterChart-' + group.id), {
        type: 'scatter', data: { datasets: [{ label:'Samples', data: group.scatter.map(d => ({x:d.x, y:d.y})), backgroundColor:'#2dd4ce', pointRadius:6, pointHoverRadius:8 }]},
        options: { plugins:{ legend:{display:false}, tooltip:{ callbacks:{ label: (ctx) => { const s = group.scatter[ctx.dataIndex]; return s.sample + ': completeness ' + s.y + '%, contamination ' + s.x + '%'; }}}}, scales:{ x:{ title:{ display:true, text:'Contamination (%)' }, grid:{color:CHART_GRID} }, y:{ title:{ display:true, text:'Completeness (%)' }, grid:{color:CHART_GRID} } } }
      });
    });

    new Chart(document.getElementById('statusChart'), {
      type: 'doughnut',
      data: { labels:Object.keys(statusData), datasets:[{ data:Object.values(statusData), backgroundColor:['#34d399','#f87171','#fbbf24'], borderWidth:0 }] },
      options: { plugins:{ legend:{ position:'bottom' } }, cutout:'68%' }
    });

    resistomeGroups.forEach(group => new Chart(document.getElementById('resistomeChart-' + group.id), {
      type: 'bar', data: { labels: group.labels, datasets: [{ label:'Samples with hit', data: group.values, backgroundColor:'#fbbf24', borderRadius:5 }] },
      options: { indexAxis:'y', plugins:{legend:{display:false}}, scales:{ x:{ beginAtZero:true, grid:{color:CHART_GRID} }, y:{ grid:{display:false} } } }
    }));
    virulenceGroups.forEach(group => new Chart(document.getElementById('virulenceChart-' + group.id), {
      type: 'bar', data: { labels: group.labels, datasets: [{ label:'Samples with hit', data: group.values, backgroundColor:'#f87171', borderRadius:5 }] },
      options: { indexAxis:'y', plugins:{legend:{display:false}}, scales:{ x:{ beginAtZero:true, grid:{color:CHART_GRID} }, y:{ grid:{display:false} } } }
    }));
  });
</script>
</body>
</html>
"""
