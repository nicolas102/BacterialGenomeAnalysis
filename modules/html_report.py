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

    # Secciones del reporte
    sections = {
        "Sample Overview": ["Sample", "Input File"],
        "Assembly Metrics": ["Genome Size", "Contigs", "Mean length", "Longest", "Shortest", "N50", "Coverage"],
        "Genome Quality (CheckM2)": ["Completeness", "Contamination"],
        "Taxonomic Assignment": ["Taxonomy", "ANI", "Species", "Clade"],
        "Genome Annotation": ["CDS", "rRNA", "tRNA", "tmRNA", "repeat_Region"],
        "Resistome Analysis": [k for k in row.keys() if any(x in k.lower() for x in ["resistance", "bla", "amr", "acquired", "mutation", "class"])],
        "Virulence Factors": [k for k in row.keys() if any(x in k.lower() for x in ["virul", "clb", "iuc", "iro", "rmp", "colibactin", "aerobactin"])],
    }

    for k in sections:
        sections[k] = [x for x in sections[k] if x in row or x in ["Sample", "Input File"]]

    # Eliminar "Sample Overview" del estado de módulos
    module_status_filtered = {m: s for m, s in module_status.items() if m.lower() != "sample overview"}

    # Plantilla HTML con logotipo que cambia según el modo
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
      transition: 0.3s;
      align-items: center;
    }
    .sidebar h2 {
      color: var(--accent-color);
      font-size: 20px;
      text-align: center;
      margin-bottom: 10px;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 8px;
    }
    .logo {
      margin-bottom: 10px;
    }
    .logo img {
      width: 160px;
      height: 160px;
      border-radius: 50%;
      transition: opacity 0.3s ease;
    }
    .info-block {
      font-size: 13px;
      margin-bottom: 20px;
      line-height: 1.5em;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 10px;
      width: 100%;
    }
    .info-block strong {
      color: var(--accent-color);
    }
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
    h1 {
      color: var(--accent-color);
      margin-top: 0;
    }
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
    input:checked + .slider {
      background-color: var(--accent-color);
    }
    input:checked + .slider:before {
      transform: translateX(24px);
    }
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
    <div class="logo">
      <img id="logo-img" src="{{ dark_logo }}" alt="BGA logo">
    </div>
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
            <tr><th>Module Status</th>
              <td>
                {% for module, status in module_status_filtered.items() %}
                  {{ module }}:
                  {% if status == "ok" %}
                    <span class="status-dot" style="color:lime;">●</span>
                  {% elif status == "skipped" %}
                    <span class="status-dot" style="color:orange;">●</span>
                  {% else %}
                    <span class="status-dot" style="color:red;">●</span>
                  {% endif %}
                  <br>
                {% endfor %}
              </td>
            </tr>
          </table>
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
          <p><em>No data available for this section</em></p>
        {% endif %}
      </div>
    {% endfor %}
  </div>

  <script>
    const tabs = document.querySelectorAll('.tab');
    const sections = document.querySelectorAll('.section');
    const toggle = document.getElementById('theme-toggle');
    const logoImg = document.getElementById('logo-img');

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
      logoImg.src = savedTheme === 'light' ? "{{ light_logo }}" : "{{ dark_logo }}";

      if (tabs.length > 0) {
        tabs[0].classList.add('active');
        sections[0].style.display = 'block';
      }
      $('table.display').DataTable();
    });

    toggle.addEventListener('change', () => {
      const mode = toggle.checked ? 'light' : 'dark';
      document.body.classList.toggle('light-mode', mode === 'light');
      logoImg.src = mode === 'light' ? "{{ light_logo }}" : "{{ dark_logo }}";
      localStorage.setItem('theme', mode);
    });
  </script>
</body>
</html>
""")

    # Rutas absolutas para los logos locales
    dark_logo = os.path.join("icon", "Dark.PNG")
    light_logo = os.path.join("icon", "Light.PNG")

    html_content = html_template.render(
        sample=args.sample,
        species=args.species,
        input_file=args.genome,
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        row=row,
        sections=sections,
        module_status_filtered=module_status_filtered,
        dark_logo=dark_logo,
        light_logo=light_logo
    )

    html_out = os.path.join(args.outdir, f"{args.sample}_report.html")
    with open(html_out, "w") as f:
        f.write(html_content)

    print(f"[HTML] Reporte interactivo generado correctamente: {html_out}")
