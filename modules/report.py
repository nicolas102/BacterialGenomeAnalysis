# modules/report.py

import os
import csv
import pandas as pd

class Report:
    def __init__(self, args):
        self.args = args
        self.report_dir = os.path.join(args.outdir, "report")
        os.makedirs(self.report_dir, exist_ok=True)
        self.tsv_path = os.path.join(self.report_dir, "report.tsv")
        self.html_path = os.path.join(self.report_dir, "report.html")

        # Encabezados base
        self.headers = [
            "Sample", "File", "Module",
            "Genome Size", "Number of contigs", "Mean length",
            "Longest", "Shortest", "N50", "Coverage",
            "Completeness", "Contamination",
            "Taxonomical classification", "ANI estimate", "ST",
            "Gene 1", "Gene 2", "Gene 3", "Gene 4", "Gene 5", "Gene 6", "Gene 7",
            "CDS", "gene", "rRNA", "tRNA", "tmRNA"
        ]

    def collect_metrics(self):
        """
        Esta función reunirá los valores a partir de los outputs generados
        por los otros módulos (assembly, metrics, taxonomy, etc.)
        Por ahora dejaremos valores simulados o placeholders.
        """
        data = {
            "Sample": self.args.samplename,
            "File": f"{self.args.samplename}.fasta",
            "Module": "Consensus",
            "Genome Size": "5.2 Mb",
            "Number of contigs": 48,
            "Mean length": 108000,
            "Longest": 390000,
            "Shortest": 1200,
            "N50": 150000,
            "Coverage": "95x",
            "Completeness": 98.7,
            "Contamination": 0.8,
            "Taxonomical classification": "Klebsiella pneumoniae",
            "ANI estimate": "99.12",
            "ST": "ST15",
            "Gene 1": "blaCTX-M-15",
            "Gene 2": "aac(6’)-Ib",
            "Gene 3": "qnrB",
            "Gene 4": "rmpA",
            "Gene 5": "ybtS",
            "Gene 6": "iroB",
            "Gene 7": "iucA",
            "CDS": 5231,
            "gene": 5120,
            "rRNA": 6,
            "tRNA": 68,
            "tmRNA": 1
        }
        return data

    def write_tsv(self, data):
        """
        Escribe el TSV con los encabezados y los datos recolectados.
        """
        with open(self.tsv_path, "w", newline='') as tsvfile:
            writer = csv.DictWriter(tsvfile, fieldnames=self.headers, delimiter="\t")
            writer.writeheader()
            writer.writerow(data)

    def generate_html(self):
        """
        Genera el archivo HTML a partir del TSV.
        """
        df = pd.read_csv(self.tsv_path, sep="\t")
        html_content = df.to_html(index=False, border=0, justify='center', classes='report-table')
        with open(self.html_path, "w") as htmlfile:
            htmlfile.write(f"""
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Genome Report - {self.args.samplename}</title>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        margin: 20px;
                        background-color: #f8f9fa;
                    }}
                    h1 {{
                        color: #333;
                    }}
                    .report-table {{
                        border-collapse: collapse;
                        width: 100%;
                    }}
                    .report-table th, .report-table td {{
                        border: 1px solid #ddd;
                        padding: 8px;
                    }}
                    .report-table th {{
                        background-color: #007BFF;
                        color: white;
                        text-align: center;
                    }}
                    .report-table tr:nth-child(even) {{
                        background-color: #f2f2f2;
                    }}
                </style>
            </head>
            <body>
                <h1>Genome Summary Report: {self.args.samplename}</h1>
                {html_content}
            </body>
            </html>
            """)

    def run(self):
        data = self.collect_metrics()
        self.write_tsv(data)
        self.generate_html()
        print(f"[REPORT] Report generated in: {self.report_dir}")
