import yaml
import os
def load_config(path="Lib/config.yaml"):
    with open(path, "r") as f:
        cfg = yaml.safe_load(f)

    # Expand environment variables like ${SMTP_USER}
    def expand(value):
        if isinstance(value, str):
            return os.path.expandvars(value)
        return value

    # Recursively expand all values
    def walk(obj):
        if isinstance(obj, dict):
            return {k: walk(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [walk(i) for i in obj]
        return expand(obj)

    return walk(cfg)