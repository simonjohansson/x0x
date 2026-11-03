"""Normal x0x mod builds: shared frozen 808 and 909, pinned stock SDK."""

from pathlib import Path
import argparse
import hashlib
import json
import os

from . import cpu, firmware, coldfire_field808, coldfire_field909

DEVICES = {
    "dt": ("digitakt-mk1", ("core", "machine-pages")),
    "dn": ("digitone-mk1", ("core-dn1", "machines-dn1")),
}


def stage(folder):
    source = cpu.ROOT / "machines" / "sdk"
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((source / "mod.json").read_text())
    manifest["sources"] = [str(source / p) for p in manifest["sources"]]
    model = coldfire_field808.write_tables(folder / "model")
    manifest["sources"].append(str(folder / "model/tables.s"))
    model["model909"] = coldfire_field909.write_tables(folder / "model")
    model["combined_table_bytes"] = model["table_bytes"] + model["model909"]["table_bytes"]
    manifest["sources"].append(str(folder / "model/tables909.s"))
    (folder / "mod.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return model


def build(device, folder=None):
    from elekloader.sdk import build as sdk
    from elekloader.sdk.sdk_alpha_build import sdk_alpha_build
    from elekloader import patch

    key, dependencies = DEVICES[device]
    inputs = cpu.source_hashes()
    project_revision = cpu.revision(cpu.ROOT)
    project_dirty = cpu.command(['git', 'status', '--porcelain'], cwd=cpu.ROOT)
    folder = Path(folder or cpu.ROOT / "out" / device).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    model = stage(folder / "mod")
    entries, revision = firmware.baseline()
    stock = firmware.verify_entry(entries[key], cpu.ROOT / "firmware", revision)
    artifacts = []
    for dependency in dependencies:
        source = cpu.ROOT / "vendor/elekloader/mods" / dependency
        artifacts.append(
            sdk.build(str(source), stock["image"], str(folder / "deps"))[0]
        )
    artifacts.append(
        sdk_alpha_build(str(folder / "mod"), stock["image"], str(folder / "deps"))[0]
    )
    outputs, manifest = patch.build(
        stock["image"], artifacts, "X0X2", log=lambda *_: None
    )
    image = folder / "x0x.syx"
    image.write_bytes(outputs["syx"])
    (folder / "link-map.json").write_text(json.dumps(manifest["_map"], indent=2) + "\n")
    if cpu.source_hashes() != inputs:
        raise ValueError('Source inputs changed during build')
    prefix = os.environ.get('ELEKLOADER_CROSS', 'm68k-elf-')
    tools = {name: cpu.tool_identity(prefix+name) for name in ('gcc', 'as', 'ld', 'objcopy')}
    report = dict(
        status="passed",
        scope="Normal combined x0x mod packaging; no emulator/device evidence implied",
        device=key,
        version="X0X2",
        stock=stock,
        elekloader_revision=revision,
        project_revision=project_revision,
        project_dirty=project_dirty,
        inputs_sha256=inputs,
        tools=tools,
        model=model,
        firmware=str(image),
        firmware_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
        linked_layout=manifest["link"]["layout"],
        sources=json.loads((folder / "mod/mod.json").read_text())["sources"],
        note="Frozen-model 808 and 909; component, emulator, device and listening evidence are reported separately.",
    )
    (folder / "build.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("device", choices=DEVICES)
    print(json.dumps(build(p.parse_args().device)))


if __name__ == "__main__":
    main()
