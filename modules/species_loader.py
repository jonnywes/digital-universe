import os, glob, importlib, yaml
from typing import Dict, Any

SPECIES_REGISTRY: Dict[str, Dict[str, Any]] = {}

def load_species_modules(species_dir="modules/species"):
    """Load all species from YAML or Python files into SPECIES_REGISTRY."""
    SPECIES_REGISTRY.clear()

    # Load YAML species
    for path in glob.glob(os.path.join(species_dir, "*.yaml")):
        with open(path, "r") as f:
            data = yaml.safe_load(f)
            if data and "id" in data:
                SPECIES_REGISTRY[data["id"]] = data
                print(f"Loaded YAML species: {data['id']}")

    # Load Python species
    for path in glob.glob(os.path.join(species_dir, "*.py")):
        if os.path.basename(path).startswith("__"):
            continue
        module_name = f"modules.species.{os.path.splitext(os.path.basename(path))[0]}"
        module = importlib.import_module(module_name)
        if hasattr(module, "load"):
            module.load({})
            # Merge module's registry
            if hasattr(module, "SPECIES_REGISTRY"):
                SPECIES_REGISTRY.update(module.SPECIES_REGISTRY)
                print(f"Loaded Python species from {module_name}")

    return SPECIES_REGISTRY

def get_species(species_id: str) -> Dict[str, Any]:
    return SPECIES_REGISTRY.get(species_id, {})

def list_species():
    return list(SPECIES_REGISTRY.keys())
