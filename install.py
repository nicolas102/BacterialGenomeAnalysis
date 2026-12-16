#!/usr/bin/env python3
import subprocess
import sys
import shutil

def run(cmd):
    print(f"\n[INSTALL] {cmd}\n")
    subprocess.run(cmd, shell=True, check=True)

def check_binary(binary):
    if shutil.which(binary) is None:
        print(f"[ERROR] '{binary}' is not available on PATH.")
        sys.exit(1)

def main():

    print("\n🧬 BacterialGenomeAnalysis – Automated installation\n")

    # 1. Check minimum dependencies.
    print("🔎 Checking dependencies...")
    check_binary("conda")

    # Mamba is preferred but not required.
    mamba_available = shutil.which("mamba") is not None
    manager = "mamba" if mamba_available else "conda"

    print(f"✔ Using environment manager: {manager}")

    # 2. Create the main pipeline environment.
    print("\n📦 Creating the main BGA environment...")
    run(f"{manager} env create -f environment.yml")

    # 3. Bakta environment (pinned version and Diamond downgrade).
    print("\n🧬 Creating bakta_env (bakta 1.12.0 + pyhmmer 0.12.0)...")
    run(
        f"{manager} create -y -n bakta_env "
        "-c conda-forge -c bioconda "
        "bakta=1.12.0 pyhmmer=0.12.0"
    )

    # 4. MLST environment.
    print("\n🧬 Creating mlst_env...")
    run(
        f"{manager} create -y -n mlst_env "
        "-c conda-forge -c bioconda "
        "mlst"
    )

    # 5. MOB-suite environment.
    print("\n🧬 Creating mob_suite_env...")
    run(
        f"{manager} create -y -n mob_suite_env "
        "-c conda-forge -c bioconda "
        "mob_suite=3.1.9"
    )

    # Isolate dependencies for CheckM2 and Kleborate.
    for env, package in (("checkm2_env", "checkm2=1.1.0"), ("kleborate_env", "kleborate=3.1.3")):
        run(f"{manager} create -y -n {env} -c conda-forge -c bioconda --strict-channel-priority {package}")

    # 6. Final user-facing message.
    print("\n✅ Installation completed successfully\n")
    print("👉 To get started:")
    print("   conda activate BGA\n")
    print("👉 Run Bakta from:")
    print("   conda activate bakta_env\n")
    print("👉 MLST:")
    print("   conda activate mlst_env\n")
    print("👉 MOB-suite:")
    print("   conda activate mob_suite_env\n")

if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print("\n❌ Installation error")
        sys.exit(1)
