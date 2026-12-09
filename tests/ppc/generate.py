"""Run the pinned XenonRecomp CLI on only the source-owned test ELF."""
from pathlib import Path
import shutil
import subprocess
import sys

from make_fixture import make_elf

# The ELF intentionally has no compiler save/restore routines; this upstream
# revision prints these messages even with known per-function boundaries.
ABSENT_RUNTIME_HELPERS = {
    f"ERROR: __{op}_{suffix} address is unspecified"
    for op in ("restgprlr", "savegprlr", "restfpr", "savefpr", "restvmx", "savevmx")
    for suffix in (("14", "64") if "vmx" in op else ("14",))
}


def main():
    tool, upstream_context, work = map(lambda s: Path(s).resolve(), sys.argv[1:])
    source = Path(__file__).resolve().parent
    work.mkdir(parents=True, exist_ok=True)
    output = work / "generated"
    output.mkdir(exist_ok=True)
    for name in ("ppc_config.h", "ppc_context.h", "ppc_recomp_shared.h",
                 "ppc_func_mapping.cpp", "ppc_recomp.0.cpp"):
        (output / name).unlink(missing_ok=True)
    shutil.copyfile(source / "fixture.toml", work / "fixture.toml")
    (work / "fixture.elf").write_bytes(make_elf())
    context = work / "fixture_context.h"
    # Turn on the fixture's indirect dispatch before the upstream defaults.
    context.write_text('#include "fixture_context.hpp"\n' + upstream_context.read_text())
    result = subprocess.run([str(tool), str(work / "fixture.toml"), str(context)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=30)
    failures = []
    for line in result.stdout.splitlines():
        if line not in ABSENT_RUNTIME_HELPERS:
            print(line)
            if not line.startswith("Recompiling functions..."):
                failures.append(line)
    required = ("ppc_config.h", "ppc_context.h", "ppc_recomp_shared.h",
                "ppc_func_mapping.cpp", "ppc_recomp.0.cpp")
    if result.returncode != 0 or failures or not all((output / n).is_file() for n in required):
        raise SystemExit(f"XenonRecomp fixture generation failed (exit {result.returncode})")


if __name__ == "__main__":
    main()
