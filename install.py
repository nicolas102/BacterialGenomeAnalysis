#!/usr/bin/env python3
import subprocess
import sys
import shutil

def run(cmd):
    print(f"\n[INSTALL] {cmd}\n")
    subprocess.run(cmd, shell=True, check=True)

def check_binary(binary):
    if shutil.which(binary) is None:
        print(f"[ERROR] '{binary}' no está disponible en el PATH.")
        sys.exit(1)

def main():

    print("\n🧬 BacterialGenomeAnalysis – Instalación automática\n")

    # 1️⃣ Verificar dependencias mínimas
    print("🔎 Verificando dependencias...")
    check_binary("conda")

    # mamba es preferido, pero no obligatorio
    mamba_available = shutil.which("mamba") is not None
    manager = "mamba" if mamba_available else "conda"

    print(f"✔ Usando gestor de entornos: {manager}")

    # 2️⃣ Crear entorno principal del pipeline
    print("\n📦 Creando entorno principal BGA_pipeline...")
    run(f"{manager} env create -f environment.yml")

    # 3️⃣ Entorno Bakta (versión fijada + Diamond downgrade)
    print("\n🧬 Creando entorno bakta_env (bakta 1.11.4 + diamond 2.1.18)...")
    run(
        f"{manager} create -y -n bakta_env "
        "-c conda-forge -c bioconda "
        "bakta=1.11.4 diamond=2.1.18"
    )

    # 4️⃣ Entorno MLST
    print("\n🧬 Creando entorno mlst_env...")
    run(
        f"{manager} create -y -n mlst_env "
        "-c conda-forge -c bioconda "
        "mlst"
    )

    # 5️⃣ Entorno MOB-suite
    print("\n🧬 Creando entorno mob_suite_env...")
    run(
        f"{manager} create -y -n mob_suite_env "
        "-c conda-forge -c bioconda "
        "mob_suite=3.1.9"
    )

    # 6️⃣ Mensaje final claro para el usuario
    print("\n✅ Instalación completada con éxito\n")
    print("👉 Para comenzar:")
    print("   conda activate BGA_pipeline\n")
    print("👉 Bakta se ejecuta desde:")
    print("   conda activate bakta_env\n")
    print("👉 MLST:")
    print("   conda activate mlst_env\n")
    print("👉 MOB-suite:")
    print("   conda activate mob_suite_env\n")

if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print("\n❌ Error durante la instalación")
        sys.exit(1)
