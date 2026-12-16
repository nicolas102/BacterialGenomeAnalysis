# modules/externalDB.py

import os
import subprocess
import tarfile
import zipfile
import shutil
from pathlib import Path

from .config import cfg_get
from .utils import PROJECT_ROOT

class ExternalDB:
    def __init__(self, base_dir=None, config=None):
        self.config = config or {}
        if base_dir is None:
            db_root = Path(cfg_get(self.config, "databases", "root", default="data/db")).expanduser()
            if not db_root.is_absolute():
                db_root = PROJECT_ROOT / db_root
            self.base_dir = str(db_root)
        else:
            self.base_dir = os.path.join(base_dir, "data", "db")

        # Database subdirectories.
        self.virulence_dir = os.path.join(self.base_dir, "virulence_db")
        self.fastani_dir   = os.path.join(self.base_dir, "fastani_db")
        self.bakta_dir     = os.path.join(self.base_dir, "bakta")
        self.checkm2_dir = os.path.join(self.base_dir, "checkm2_db")

        # Create database directories.
        os.makedirs(self.virulence_dir, exist_ok=True)
        os.makedirs(self.fastani_dir, exist_ok=True)
        os.makedirs(self.bakta_dir, exist_ok=True)
        os.makedirs(self.checkm2_dir, exist_ok=True)

    def download_file(self, url, out_path):
        print(f"[DB] Downloading {os.path.basename(out_path)}...")

        subprocess.run([
            "curl",
            "-L",
            url,
            "-o",
            out_path
        ], check=True)

    def install_from_bundle(self, files):
        """
        Download and install VFDB and FastANI from individual Zenodo files.
        """

        print("[DB] Downloading external databases...")

        for filename, url in files.items():

            destination = os.path.join(self.base_dir, filename)

            if os.path.exists(destination):
                print(f"[DB] {filename} already exists. Skipping download.")
                continue

            self.download_file(url, destination)

        #
        # -------------------------
        # VFDB
        # -------------------------
        #

        vfdb_fasta = os.path.join(self.base_dir, "VFDB.fas")

        if os.path.exists(vfdb_fasta):

            final_fasta = os.path.join(
                self.virulence_dir,
                "vfdb_core.fasta"
            )

            shutil.move(vfdb_fasta, final_fasta)

            print("[DB] Formatting VFDB...")

            subprocess.run([
                "makeblastdb",
                "-in",
                final_fasta,
                "-dbtype",
                "nucl",
                "-out",
                os.path.join(
                    self.virulence_dir,
                    "vfdb_core"
                )
            ], check=True)

        #
        # -------------------------
        # Metadata
        # -------------------------
        #

        vfdb_meta = os.path.join(
            self.base_dir,
            "vfdb_metadata.tsv"
        )

        if os.path.exists(vfdb_meta):

            shutil.move(
                vfdb_meta,
                os.path.join(
                    self.virulence_dir,
                    "vfdb_metadata.tsv"
                )
            )

            print("[DB] VFDB metadata installed.")

        #
        # -------------------------
        # FastANI
        # -------------------------
        #

        fastani_tar = os.path.join(
            self.base_dir,
            "fastani_ref.tar.gz"
        )

        if os.path.exists(fastani_tar):

            print("[DB] Extracting FastANI database...")

            with tarfile.open(fastani_tar, "r:gz") as tar:
                tar.extractall(self.fastani_dir)

            os.remove(fastani_tar)

        print("[DB] VFDB and FastANI successfully installed.")

    def install_bakta(self):
        """Install the light Bakta database and remove corrupted downloads."""
        print("[DB] Installing Bakta DB (light)...")

        os.makedirs(self.bakta_dir, exist_ok=True)
        amr_db_path = os.path.join(self.bakta_dir, "amrfinderplus-db")
        os.makedirs(amr_db_path, exist_ok=True)

        # AMRFinderPlus
        print(f"[DB] Pre-installing the AMRFinderPlus database in: {amr_db_path}")
        try:
            subprocess.run([
                "amrfinder_update",
                "--force_update",
                "--database", amr_db_path
            ], check=True)
            print("[DB] AMRFinderPlus database installed successfully.")
        except subprocess.CalledProcessError:
            print("[DB] WARNING: Could not update AMRFinderPlus. Continuing...")

        # Remove stale or corrupted download artifacts.
        for fname in os.listdir(self.bakta_dir):
            if fname.startswith("db-light"):
                path = os.path.join(self.bakta_dir, fname)
                print(f"[DB] Removing corrupted Bakta DB artifact: {path}")
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)

        # Bakta database.
        print("[DB] Downloading the Bakta database (light)...")
        bakta_env = cfg_get(self.config, "environments", "bakta", default="bakta_env")
        try:
            subprocess.run([
                "conda", "run", "-n", bakta_env,
                "bakta_db", "download",
                "--output", self.bakta_dir,
                "--type", "light"
            ], check=True)
            print("[DB] Bakta database installed successfully.")
        except subprocess.CalledProcessError:
            print("[DB] WARNING: Bakta DB could not be downloaded from Zenodo. Please retry later.")

    def install_checkm2(self):
        """Download and install the CheckM2 database."""
        print("[DB] Downloading and installing CheckM2 database ...")

        try:
            subprocess.run([
                "conda", "run", "-n", cfg_get(self.config, "environments", "checkm2", default="checkm2_env"),
                "checkm2", "database", "--download",
                "--path", self.checkm2_dir
            ], check=True)

            print(f"[DB] CheckM2 database installed at {self.checkm2_dir}")
            print("[DB] BGA will locate the DIAMOND database in this directory.")

        except subprocess.CalledProcessError:
            print("[DB] WARNING: CheckM2 DB could not be downloaded (Zenodo issue).")
            print("[DB] You can retry later with: conda run -n checkm2_env checkm2 database --download --path <dir>")

    def install_all(self, files):
        """Install all required external databases."""
        print("[DB] === Installing external databases ===")
        self.install_from_bundle(files)
        self.install_bakta()
        self.install_checkm2()
        print(f"[DB] === Installation completed in {self.base_dir} ===")
