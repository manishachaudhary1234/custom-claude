import yaml
from pathlib import Path


def load_config() -> dict:
    """Load settings from config.yaml at the project root."""
    config_path = Path(__file__).parent.parent / "config.yaml"
    return yaml.safe_load(config_path.read_text())

config = load_config()
