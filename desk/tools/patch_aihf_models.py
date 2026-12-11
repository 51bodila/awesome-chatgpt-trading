"""Helper for the install script (install.ps1 / install.sh): add the desk's OpenAI model ids to ai-hedge-fund's model list.

aihf routes any model id that is not in hedge_fund/llm/api_models.json to another provider, so new OpenAI ids
(such as gpt-6.3-astra) must be listed with provider "OpenAI". This edits the installed copy only; run again after
upgrading aihf. Run it with the aihf venv's python. Model ids: command-line arguments, else OTA_MODEL_ANALYST, else gpt-6.3-astra.
"""
import json
import os
import sys
from pathlib import Path

try:
    import hedge_fund.llm as llm_pkg
except ImportError:
    sys.exit("aihf is not installed in this Python environment")

ids = sys.argv[1:] or [os.environ.get("OTA_MODEL_ANALYST", "gpt-6.3-astra")]
path = Path(llm_pkg.__file__).parent / "api_models.json"
models = json.loads(path.read_text(encoding="utf-8"))
have = {m["model_name"] for m in models}
added = [mid for mid in ids if mid not in have]
models += [{"display_name": mid, "model_name": mid, "provider": "OpenAI"} for mid in added]
path.write_text(json.dumps(models, indent=2), encoding="utf-8")
print(f"{path}: added {', '.join(added) or 'nothing (already listed)'}")
