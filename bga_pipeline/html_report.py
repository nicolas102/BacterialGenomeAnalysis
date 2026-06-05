# modules/html_report.py

import os
import pandas as pd
from jinja2 import Template
from datetime import datetime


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
