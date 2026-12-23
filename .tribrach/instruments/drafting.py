"""Observe launch settings through serve's argument builder without a GPU."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from serve import qwen4_kind as kind, server
from strata_cli.launch import runner, settings
from strata_control import drafting, qwen4_family as family, tune_knobs


def observe(root):
    rt = root / "main/balanced/mtp/rt"
    rt.mkdir(parents=True)
    for file in ("dense.bin", "dense.txt", "experts.strata"):
        (rt / file).write_bytes(b"x")
    (rt / "experts.txt").write_text("strata_file " + str(rt / "experts.strata"))
    args = family.main_engine_args(family.main_paths(root, "Balanced"), root / family.PLE_FILES["Q4"],
                                   ctx=32768, kv="int8", vision=False, build="Balanced", backend="hip")
    base = dict(backend="hip", arch=family.ARCH, exe=family.exe_reference("Balanced", "hip", env={}),
                model_name=family.model_key("Balanced"), parallel=1, drafting="off", args=args)
    configs = {"base": base, "saved": dict(base, qwen4_mtp=str(rt), qwen4_mtp_mode="on")}
    scenarios = Path(__file__).resolve().parents[1] / "scenarios/drafting.json"
    for name, source, choices in json.loads(scenarios.read_text()):
        launch = settings.LaunchSettings(family=family.FAMILY, **choices)
        cfg = runner.derive_config(configs[source], launch, bool_flags=tune_knobs.BOOL_FLAGS)
        configs[name] = cfg
        hw = ("hip", ["gfx1201"])
        with (patch.object(kind, "probe", return_value={"mtp": "1"}),
              patch.object(kind, "engine_card_archs", return_value=hw[1]),
              patch.object(drafting, "hardware_for", return_value=hw),
              patch.object(drafting, "hardware_of_config", return_value=hw),
              patch.object(server, "drafting_vram_mib", return_value=32768),
              contextlib.redirect_stdout(io.StringIO())):
            argv = server.engine_args(cfg, None, announce=False)
        yield dict(name=name, rt=str(rt), argv=argv, choices=choices)


with tempfile.TemporaryDirectory() as d:
    print(json.dumps(list(observe(Path(d))), indent=2).replace(d, "ROOT"))
