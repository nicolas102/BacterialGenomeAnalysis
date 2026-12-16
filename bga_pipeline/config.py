import copy
from pathlib import Path

import yaml

from .utils import PROJECT_ROOT


DEFAULT_CONFIG = {
    "general": {
        "threads": 8,
        "outdir": "results/",
    },
    "resources": {
        "threads": 8,
        "trimmomatic_threads": 4,
        "bakta_threads": 6,
        "fastani_threads": 8,
        "amrfinder_threads": 8,
        "checkm2_threads": 8,
        "flye_threads": 12,
        "spades_threads": 8,
        "spades_memory_gb": 64,
    },
    "environments": {
        "checkm2": "checkm2_env",
        "kleborate": "kleborate_env",
        "bakta": "bakta_env",
        "mlst": "mlst_env",
        "mob_suite": "mob_suite_env",
    },
    "databases": {
        "root": "data/db",
    },
    "assembly": {
        "short_reads": "spades",
        "long_reads": "flye",
        "hybrid": "spades",
        "min_contig_length": 1000,
    },
}


def _deep_merge(base, override):
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(config_path=None):
    path = Path(config_path) if config_path else PROJECT_ROOT / "config.yaml"
    if not path.exists():
        return copy.deepcopy(DEFAULT_CONFIG)

    with open(path, encoding="utf-8") as handle:
        user_config = yaml.safe_load(handle) or {}

    return _deep_merge(DEFAULT_CONFIG, user_config)


def get_config(args=None):
    if args is not None and hasattr(args, "config_data"):
        return args.config_data
    return load_config(getattr(args, "config", None) if args is not None else None)


def cfg_get(config, *keys, default=None):
    value = config
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return default
        value = value[key]
    return value


def get_env(args, name):
    config = get_config(args)
    return cfg_get(config, "environments", name, default=DEFAULT_CONFIG["environments"][name])


def get_resource(args, name, default=None):
    config = get_config(args)
    return cfg_get(config, "resources", name, default=default)


def get_database_root(args=None):
    config = get_config(args)
    root = Path(cfg_get(config, "databases", "root", default="data/db")).expanduser()
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    return root


def get_database_path(args, *parts):
    return get_database_root(args).joinpath(*parts)
