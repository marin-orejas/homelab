import pathlib
import sys

import yaml

failed = False
paths = sorted(pathlib.Path("kubernetes").rglob("*.yaml")) + sorted(pathlib.Path("kubernetes").rglob("*.yml"))
for path in paths:
    for doc in yaml.safe_load_all(path.read_text()):
        if not isinstance(doc, dict) or doc.get("kind") != "Secret":
            continue
        values = {**(doc.get("data") or {}), **(doc.get("stringData") or {})}
        plain = sorted(key for key, value in values.items() if not str(value).startswith("ENC["))
        if "sops" not in doc or plain:
            name = (doc.get("metadata") or {}).get("name")
            print(f"{path}: Secret {name} is not encrypted with SOPS: {', '.join(plain) or 'no sops metadata'}")
            failed = True
sys.exit(failed)
