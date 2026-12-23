"""Execute Lean-generated scenarios from a Strata terminal/ checkout."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools.test_qwen4_mtp_repair_load import BIG, F, K, R, TerminalStart, converted_layer, main_config


def observe(case, root):
    cfg = main_config(root)
    rt = converted_layer(root)
    if not case["complete"]:
        (rt / "dense.bin").unlink()
    path = root / "run.json"
    path.write_text(json.dumps(cfg))
    attempts = 0

    def ensure():
        nonlocal attempts
        attempts += 1
        if case["setup"] == "error":
            raise R.LaunchError("no connection", "", 1)
        if case["setup"] == "success":
            path.write_text(json.dumps({**cfg, F.MTP_CONFIG_KEY: str(rt), F.MTP_MODE_KEY: "auto"}))
        return path

    runner, said = TerminalStart().fake(ensure)
    with patch("strata_control.drafting.card_vram_mib", return_value=BIG * 1024):
        got = R.Runner.repair_qwen4_mtp(runner, path)
    effective = json.loads(got.read_text())
    argv = K.extra_args(effective, list(effective["args"]), None, announce=False)
    return dict(scenario=case, attempts=attempts, warnings=[s for s, level in said if level == "warn"],
                argv=argv, rt=str(rt))


rows = []
for scenario in json.loads(Path(sys.argv[1]).read_text()):
    with tempfile.TemporaryDirectory() as folder:
        rows.append(json.loads(json.dumps(observe(scenario, Path(folder))).replace(folder, "ROOT")))
print(json.dumps(rows, indent=2))
