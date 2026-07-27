# modules/html_report.py

import os
import json
from collections import Counter
from datetime import datetime

import pandas as pd
from jinja2 import Template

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
    Genera un reporte HTML tipo dashboard con panel lateral,
    modo claro/oscuro intercambiable, y contenido dinámico por pestañas.
    """
    df = pd.read_csv(tsv_file, sep="\t")
    row = df.iloc[0].to_dict()

    # ✅ Obtener el Input File desde la columna 'File' del TSV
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

    if os.path.exists(mobtyper_file):
        try:
            df_mob = pd.read_csv(mobtyper_file, sep="\t")

            # Filtrar entradas válidas
            df_mob = df_mob[df_mob["primary_cluster_id"].notna()]
            df_mob = df_mob[df_mob["primary_cluster_id"] != "-"]

            if not df_mob.empty:
                # 1️⃣ MOB primary clusters
                mob_context["MOB primary clusters"] = "; ".join(
                    sorted(df_mob["primary_cluster_id"].unique())
                )

                # 2️⃣ Mash nearest neighbor
                nn = df_mob["mash_nearest_neighbor"].dropna()
                nn = nn[nn != "-"]
                if not nn.empty:
                    mob_context["Mash nearest neighbor"] = "; ".join(sorted(nn.unique()))

                # 3️⃣ Mash distance (mínima)
                dist = pd.to_numeric(
                    df_mob["mash_neighbor_distance"], errors="coerce"
                ).dropna()
                if not dist.empty:
                    mob_context["Mash distance"] = f"{dist.min():.4f}"

                # 4️⃣ Predicted host range
                host = df_mob["predicted_host_range_overall_name"].dropna()
                host = host[host != "-"]
                if not host.empty:
                    mob_context["Predicted host range"] = "; ".join(sorted(host.unique()))

                # 5️⃣ Associated PMIDs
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
    # Inferencia coherente del estado de módulos
    # =========================================

    def infer_module_status(row, evidence_fields):
        """
        Determina el estado real del módulo a partir de sus resultados.
        """
        values = [
            row.get(f)
            for f in evidence_fields
            if f in row
        ]

        if not values:
            return "skipped"

        valid = [
            v for v in values
            if v not in ["NA", "FAIL", None, "", 0, "0"]
        ]

        if not valid:
            return "warning"

        return "ok"

    # Evidencias mínimas por módulo (contrato biológico)
    MODULE_EVIDENCE = {
        "Assembly Metrics": [
            "Genome Size", "Contigs", "N50"
        ],
        "Genome Quality (CheckM2)": [
            "Completeness", "Contamination"
        ],
        "Taxonomic Assignment": [
            "Taxonomy", "ANI"
        ],
        "Genome Annotation": [
            "CDSs", "rRNAs", "tRNAs"
        ],
        "Plasmid Analysis": [
            "Plasmid count",
            "MOB primary clusters",
            "Plasmid mobility"
        ],
        "Virulence Factors": [
            k for k in row.keys()
            if k.lower().startswith("virulence_")
        ]
    }

    if args.species.lower() in ["pseudomonas", "generic"]:

        resistome_fields = [
            k for k in row.keys()
            if k.upper() in ALLOWED_RESISTOME_CLASSES
               and row.get(k) not in ["NA", "", None, 0, "0"]
        ]
    else:
        resistome_fields = [
            k for k in row.keys()
            if any(x in k.lower() for x in [
                "resistance", "bla", "amr", "acquired", "mutation", "class"
            ])
        ]
    MODULE_EVIDENCE["Resistome Analysis"] = resistome_fields

    # Recalcular estados de TODOS los módulos de forma homogénea
    module_status = {}

    for module, fields in MODULE_EVIDENCE.items():
        module_status[module] = infer_module_status(row, fields)

    # ===============================
    # MLST fields (dinámicos)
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

    # Secciones del reporte
    sections = {
        "Sample Overview": ["Sample", "Input File", "Species mode", "Module Status"],
        "Assembly Metrics": ["Genome Size", "Contigs", "Mean length", "Longest", "Shortest", "N50", "Coverage"],
        "Genome Quality (CheckM2)": ["Completeness", "Contamination"],
        "Taxonomic Assignment": ["Taxonomy", "ANI", "ST", "MLST profile", *mlst_gene_fields],
        "Genome Annotation": ["CDSs", "pseudogenes", "hypotheticals", "rRNAs", "tRNAs", "tmRNAs", "ncRNAs", "repeat_Region", "CRISPR", "sORFs", "gaps", "oriCs", "oriVs", "oriTs"],
        "Plasmid Analysis": ["Plasmid count", "Plasmid total size (bp)", "Plasmid mobility", "Plasmid replicons", "Plasmid relaxases", "Plasmid MPF types", "Any circular plasmid", "Mash nearest neighbor", "Mash distance", "MOB primary clusters", "Predicted host range", "Associated PMIDs"],
        "Resistome Analysis": resistome_fields,
        "Virulence Factors": [k for k in row.keys() if any(x in k.lower() for x in ["virul", "clb", "iuc", "iro", "rmp", "colibactin", "aerobactin"])],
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

    # Eliminar "Sample Overview" del estado de módulos
    module_status_filtered = module_status

    # 🔹 Colores de estado
    status_colors = {
        "ok": "limegreen",
        "warning": "orange",
        "skipped": "gray",
        "not_applicable": "gray",
        "failed": "crimson"
    }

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

    # Plantilla HTML actualizada
    html_template = Template("""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>BGA Report – {{ sample }}</title>
  <link rel="stylesheet" href="https://cdn.datatables.net/1.13.4/css/jquery.dataTables.min.css">
  <script src="https://code.jquery.com/jquery-3.5.1.js"></script>
  <script src="https://cdn.datatables.net/1.13.4/js/jquery.dataTables.min.js"></script>
  <style>
    :root {
      --bg-color: #121212;
      --sidebar-bg: #1f1f1f;
      --text-color: #e0e0e0;
      --accent-color: #6c8cff;
      --table-bg: #1e1e1e;
      --border-color: #333;
    }
    body.light-mode {
      --bg-color: #f4f6fa;
      --sidebar-bg: #ffffff;
      --text-color: #222;
      --accent-color: #3b5bfd;
      --table-bg: #ffffff;
      --border-color: #ccc;
    }
    body {
      font-family: 'Segoe UI', Roboto, sans-serif;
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
    h1, h2 { color: var(--accent-color); margin-top: 0; }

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
  </style>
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
      <button class="tab" onclick="openSection('{{ section|replace(' ', '_') }}')">{{ section }}</button>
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
          <table>
            <thead><tr><th>Module</th><th>Status</th></tr></thead>
            <tbody>
              {% for module, status in module_status_filtered.items() %}
                {% set color = status_colors.get(status.lower(), "gray") %}
                <tr>
                  <td>{{ module }}</td>
                  <td><span class="status-dot" style="color:{{ color }}">●</span>{{ status }}</td>
                </tr>
              {% endfor %}
            </tbody>
          </table>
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
            <p><em>No data available for this section.</em></p>
          {% endif %}
        {% endif %}
     </div>
    {% endfor %}
  </div>

  <script>
    const tabs = document.querySelectorAll('.tab');
    const sections = document.querySelectorAll('.section');
    const toggle = document.getElementById('theme-toggle');

    function openSection(sectionId) {
      sections.forEach(s => s.style.display = 'none');
      document.getElementById(sectionId).style.display = 'block';
      tabs.forEach(t => t.classList.remove('active'));
      event.target.classList.add('active');
    }

    document.addEventListener('DOMContentLoaded', function() {
      const savedTheme = localStorage.getItem('theme') || 'dark';
      document.body.classList.toggle('light-mode', savedTheme === 'light');
      toggle.checked = savedTheme === 'light';

      if (tabs.length > 0) {
        tabs[0].classList.add('active');
        sections[0].style.display = 'block';
      }
      $('table.display').DataTable();
    });

    toggle.addEventListener('change', () => {
      const mode = toggle.checked ? 'light' : 'dark';
      document.body.classList.toggle('light-mode', mode === 'light');
      localStorage.setItem('theme', mode);
    });
  </script>
</body>
</html>
""")

    html_content = html_template.render(
        sample=args.sample,
        species=args.species,
        input_file=input_file_tsv,  # ✅ Ahora viene del TSV
        input_type=get_input_type(args),
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        row=row,
        sections=sections,
        module_status_filtered=module_status_filtered,
        status_colors=status_colors,
        virulence_by_category=virulence_by_category,
        is_klebsiella=is_klebsiella,
    )

    html_out = os.path.join(args.outdir, f"{args.sample}_report.html")
    with open(html_out, "w") as f:
        f.write(html_content)

    print(f"[HTML] Reporte MultiQC-like generado correctamente: {html_out}")


# =========================================================
# Multi-sample batch dashboard
# =========================================================

def _extract_resistome_hits(d):
    """Return the set of resistance classes/fields with a real (non-empty) hit in row `d`."""
    hits = set()
    for k, v in d.items():
        if v in ("NA", "", None, 0, "0"):
            continue
        ku = str(k).upper()
        kl = str(k).lower()
        if ku in ALLOWED_RESISTOME_CLASSES or any(
            x in kl for x in ["resistance", "bla", "amr", "acquired", "mutation", "class"]
        ):
            hits.add(k)
    return hits


def _extract_virulence_hits(d):
    """Return {category: count} for virulence categories with a real hit in row `d`."""
    hits = {}
    for k, v in d.items():
        if not str(k).startswith("Virulence_") or str(k).endswith("_count"):
            continue
        count_key = f"{k}_count"
        count = _safe_float(d.get(count_key), 0) or 0
        if count > 0:
            hits[k.replace("Virulence_", "")] = int(count)
    return hits


def generate_batch_dashboard(parent_outdir, batch_results):
    """
    Genera un dashboard comparativo multi-muestra: panel lateral de navegación,
    tarjetas KPI, anillos de calidad, gráficos comparativos (ensamblaje,
    taxonomía, resistoma, virulencia) y una tabla interactiva con todas las
    muestras.
    """

    # -------------------------------------------------
    # 1. Recolectar datos por muestra
    # -------------------------------------------------
    rows = []
    resistome_counter = Counter()
    virulence_counter = Counter()
    taxonomy_counter = Counter()
    st_counter = Counter()

    for result in sorted(batch_results, key=lambda x: x["sample"]):
        row = {
            "Sample": result["sample"],
            "Status": result["status"],
            "Input type": result["input_type"],
            "Error": result["error"] or "—",
            "Report": f"{result['sample']}/{result['sample']}_report.html",
        }

        metrics = ["Genome Size", "Contigs", "N50", "Completeness", "Contamination",
                   "Taxonomy", "ANI", "ST", "Plasmid count"]
        for m in metrics:
            row[m] = "NA"
        row["Resistome hits"] = 0
        row["Virulence hits"] = 0

        report_tsv = os.path.join(result["outdir"], f"{result['sample']}_final_report.tsv")

        if result["status"] == "completed" and os.path.isfile(report_tsv):
            try:
                df = pd.read_csv(report_tsv, sep="\t")
                d = df.iloc[0].to_dict()

                for m in metrics:
                    row[m] = d.get(m, "NA")

                resistome_hits = _extract_resistome_hits(d)
                virulence_hits = _extract_virulence_hits(d)

                row["Resistome hits"] = len(resistome_hits)
                row["Virulence hits"] = sum(virulence_hits.values())

                resistome_counter.update(resistome_hits)
                virulence_counter.update(virulence_hits.keys())

                taxonomy = d.get("Taxonomy")
                if taxonomy not in ("NA", "", None):
                    taxonomy_counter[str(taxonomy)] += 1

                st = d.get("ST")
                if st not in ("NA", "", None):
                    st_counter[str(st)] += 1

            except Exception as e:
                row["Status"] = "warning"
                row["Error"] = f"Could not read final TSV: {e}"

        rows.append(row)

    # -------------------------------------------------
    # 2. KPIs generales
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
    # 3. Datos para gráficos
    # -------------------------------------------------
    completed_rows = [r for r in rows if r["Status"] == "completed"]

    chart_labels = [r["Sample"] for r in completed_rows]
    chart_n50 = [_safe_float(r.get("N50"), 0) for r in completed_rows]
    chart_genome_size = [_safe_float(r.get("Genome Size"), 0) for r in completed_rows]

    status_counts = {"Completed": completed, "Failed": failed, "Warning": warning}

    scatter_data = []
    for r in completed_rows:
        comp = _safe_float(r.get("Completeness"))
        cont = _safe_float(r.get("Contamination"))
        if comp is not None and comp > 0 and cont is not None and cont >= 0:
            scatter_data.append({"x": cont, "y": comp, "sample": r["Sample"]})

    top_taxa = taxonomy_counter.most_common(8)
    taxonomy_labels = [t[0] for t in top_taxa]
    taxonomy_values = [t[1] for t in top_taxa]

    top_resistome = resistome_counter.most_common(10)
    resistome_labels = [x[0] for x in top_resistome]
    resistome_values = [x[1] for x in top_resistome]

    top_virulence = virulence_counter.most_common(10)
    virulence_labels = [x[0] for x in top_virulence]
    virulence_values = [x[1] for x in top_virulence]

    top_st = st_counter.most_common(8)

    # -------------------------------------------------
    # 4. Render
    # -------------------------------------------------
    template = Template(_BATCH_DASHBOARD_TEMPLATE)
    html_out = os.path.join(str(parent_outdir), "bga_multi_sample_dashboard.html")

    with open(html_out, "w", encoding="utf-8") as f:
        f.write(template.render(
            rows=rows,
            columns=["Sample", "Status", "Input type", "Genome Size", "Contigs", "N50",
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
            chart_labels=chart_labels,
            chart_n50=chart_n50,
            chart_genome_size=chart_genome_size,
            status_counts=status_counts,
            scatter_data=scatter_data,
            taxonomy_labels=taxonomy_labels,
            taxonomy_values=taxonomy_values,
            top_taxa=top_taxa,
            resistome_labels=resistome_labels,
            resistome_values=resistome_values,
            virulence_labels=virulence_labels,
            virulence_values=virulence_values,
            top_st=top_st,
            date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        ))

    print(f"[Dashboard] Generado: {html_out}")
    return html_out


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
</style>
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
      <div class="grid-2">
        <div class="panel">
          <h3>N50 by sample</h3>
          <div class="panel-sub">Contiguity comparison across completed samples</div>
          <canvas id="n50Chart"></canvas>
        </div>
        <div class="panel">
          <h3>Genome size by sample</h3>
          <div class="panel-sub">Assembly span (bp)</div>
          <canvas id="genomeSizeChart"></canvas>
        </div>
      </div>
      <div class="grid-2">
        <div class="panel">
          <h3>Completeness vs. contamination</h3>
          <div class="panel-sub">CheckM2 quality per sample — lower right is ideal</div>
          <canvas id="scatterChart"></canvas>
        </div>
        <div class="panel">
          <h3>Sequence types (ST)</h3>
          <div class="panel-sub">Most frequent MLST sequence types in this batch</div>
          <div class="bubble-grid">
            {% for st, n in top_st %}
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
    </div>

    <!-- ============ TAXONOMY ============ -->
    <div id="sec-taxonomy" class="section">
      <div class="panel">
        <h3>Taxonomic composition of the batch</h3>
        <div class="panel-sub">Most frequent taxa assigned across all samples</div>
        <div class="bubble-grid">
          {% for tax, n in top_taxa %}
            <div class="bubble">
              <div class="ring" style="--pct: {{ (n/total*100) if total else 0 }}"><span>{{ n }}</span></div>
              <div><div class="tx-name">{{ tax }}</div><div class="tx-count">{{ n }} sample{{ 's' if n != 1 else '' }}</div></div>
            </div>
          {% else %}
            <p style="color:var(--text-dim); font-size:13px;">No taxonomy data available.</p>
          {% endfor %}
        </div>
      </div>
    </div>

    <!-- ============ RESISTOME ============ -->
    <div id="sec-resistome" class="section">
      <div class="panel">
        <h3>Most prevalent resistance classes</h3>
        <div class="panel-sub">Number of samples with a detected hit, by resistance class/field</div>
        <canvas id="resistomeChart"></canvas>
      </div>
    </div>

    <!-- ============ VIRULENCE ============ -->
    <div id="sec-virulence" class="section">
      <div class="panel">
        <h3>Most prevalent virulence categories</h3>
        <div class="panel-sub">Number of samples with a detected hit, by virulence category</div>
        <canvas id="virulenceChart"></canvas>
      </div>
    </div>

    <!-- ============ SAMPLES TABLE ============ -->
    <div id="sec-samples" class="section">
      <div class="table-wrap">
        <h3 style="margin:2px 0 14px;">All samples</h3>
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
                    <span class="badge {{ row[col].lower() }}">{{ row[col] }}</span>
                  {% elif col == 'Report' and row['Status'] != 'failed' %}
                    <a href="{{ row[col] }}" target="_blank">View report</a>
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
    $('#samplesTable').DataTable({ pageLength: 10, order: [[0,'asc']], columnDefs:[{targets:-1, orderable:false}] });

    const chartLabels = {{ chart_labels|tojson }};
    const chartN50 = {{ chart_n50|tojson }};
    const chartGenomeSize = {{ chart_genome_size|tojson }};
    const statusData = {{ status_counts|tojson }};
    const scatterData = {{ scatter_data|tojson }};
    const resistomeLabels = {{ resistome_labels|tojson }};
    const resistomeValues = {{ resistome_values|tojson }};
    const virulenceLabels = {{ virulence_labels|tojson }};
    const virulenceValues = {{ virulence_values|tojson }};

    new Chart(document.getElementById('n50Chart'), {
      type: 'bar',
      data: { labels: chartLabels, datasets: [{ label:'N50 (bp)', data: chartN50, backgroundColor:'#2dd4ce', borderRadius:5 }] },
      options: { plugins:{legend:{display:false}}, scales:{ y:{ beginAtZero:true, grid:{color:CHART_GRID} }, x:{ grid:{display:false} } } }
    });

    new Chart(document.getElementById('genomeSizeChart'), {
      type: 'bar',
      data: { labels: chartLabels, datasets: [{ label:'Genome size (bp)', data: chartGenomeSize, backgroundColor:'#8b7cf6', borderRadius:5 }] },
      options: { plugins:{legend:{display:false}}, scales:{ y:{ beginAtZero:true, grid:{color:CHART_GRID} }, x:{ grid:{display:false} } } }
    });

    new Chart(document.getElementById('statusChart'), {
      type: 'doughnut',
      data: { labels:Object.keys(statusData), datasets:[{ data:Object.values(statusData), backgroundColor:['#34d399','#f87171','#fbbf24'], borderWidth:0 }] },
      options: { plugins:{ legend:{ position:'bottom' } }, cutout:'68%' }
    });

    new Chart(document.getElementById('scatterChart'), {
      type: 'scatter',
      data: { datasets: [{
        label:'Samples',
        data: scatterData.map(d => ({x:d.x, y:d.y})),
        backgroundColor:'#2dd4ce',
        pointRadius:6, pointHoverRadius:8
      }]},
      options: {
        plugins:{ legend:{display:false}, tooltip:{ callbacks:{ label: (ctx) => {
          const s = scatterData[ctx.dataIndex];
          return s.sample + ': completeness ' + s.y + '%, contamination ' + s.x + '%';
        }}}},
        scales:{
          x:{ title:{ display:true, text:'Contamination (%)' }, grid:{color:CHART_GRID} },
          y:{ title:{ display:true, text:'Completeness (%)' }, grid:{color:CHART_GRID} }
        }
      }
    });

    new Chart(document.getElementById('resistomeChart'), {
      type: 'bar',
      data: { labels: resistomeLabels, datasets: [{ label:'Samples with hit', data: resistomeValues, backgroundColor:'#fbbf24', borderRadius:5 }] },
      options: { indexAxis:'y', plugins:{legend:{display:false}}, scales:{ x:{ beginAtZero:true, grid:{color:CHART_GRID} }, y:{ grid:{display:false} } } }
    });

    new Chart(document.getElementById('virulenceChart'), {
      type: 'bar',
      data: { labels: virulenceLabels, datasets: [{ label:'Samples with hit', data: virulenceValues, backgroundColor:'#f87171', borderRadius:5 }] },
      options: { indexAxis:'y', plugins:{legend:{display:false}}, scales:{ x:{ beginAtZero:true, grid:{color:CHART_GRID} }, y:{ grid:{display:false} } } }
    });
  });
</script>
</body>
</html>
"""
