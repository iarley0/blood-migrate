import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


binary = str(Path(sys.argv[1]).resolve())


def run(project, expected_code, *args):
    result = subprocess.run([binary, *args], cwd=project, text=True, capture_output=True)
    if result.returncode != expected_code:
        raise AssertionError(f"exit {result.returncode}, expected {expected_code}: {result.stderr}{result.stdout}")
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory(prefix="blood-migrate-e2e-") as temporary:
    root = Path(temporary)
    test_home = root / "home"
    test_toolchains = test_home / ".blood" / "toolchains"
    test_toolchains.mkdir(parents=True)
    toolchain = Path.home() / ".blood" / "toolchains" / "v0.0.30"
    if not toolchain.is_dir():
        raise AssertionError(f"Blood 0.0.30 toolchain not found at {toolchain}")
    (test_toolchains / "v0.0.30").symlink_to(toolchain, target_is_directory=True)
    os.environ["HOME"] = str(test_home)
    source_dir = root / "src"
    source_dir.mkdir()
    package = '''Package {
    name: "fixture"
    version: "0.1.0"
    toolchain: "0.0.29"
    entry: "fixture.main"
}
'''
    (root / "package.blood").write_text(package)
    (source_dir / "main.blood").write_text('''namespace fixture

pub fn new_fn() -> u64 { 42 }
pub fn main() -> u64 { old_fn() }
''')
    diff_path = root / "api-diff.txt"
    diff_path.write_text("## Changed (1)\n- fn api.old_fn() -> u64\n+ fn api.new_fn() -> u64\n")
    common = [
        "--from", "0.0.29", "--to", "0.0.30", "--path", str(root),
        "--api-diff", str(diff_path), "--no-native-rewrite", "--json",
    ]

    plan = run(root, 1, "plan", *common)
    assert "new_fn()" in plan["diff"]
    assert "old_fn()" in (source_dir / "main.blood").read_text()

    clean = run(root, 0, "apply", *common, "--allow-dirty")
    assert clean["clean"] and clean["auto_fixed_count"] == 1
    assert "new_fn()" in (source_dir / "main.blood").read_text()

    (source_dir / "main.blood").write_text('''namespace fixture

pub fn new_fn() -> u64 { 42 }
pub fn main() -> u64 { old_fn() }
''')
    (source_dir / "manual.blood").write_text('''namespace fixture

pub fn manual() -> u64 { manual_fn() }
''')
    dry_run = run(root, 1, "apply", *common, "--dry-run")
    assert dry_run["diff"] and len(dry_run["remaining_diagnostics"]) == 1
    assert "old_fn()" in (source_dir / "main.blood").read_text()

    partial = run(root, 1, "apply", *common, "--allow-dirty")
    assert not partial["clean"] and partial["auto_fixed_count"] == 1
    assert len(partial["remaining_diagnostics"]) == 1
    assert partial["remaining_diagnostics"][0]["file"] == "src/manual.blood"
    assert "new_fn()" in (source_dir / "main.blood").read_text()

    chain = run(root, 0, "diff", "--from", "0.0.28", "--to", "0.0.30", "--path", str(root), "--json")
    assert "0.0.29 api-diff" in chain["artifact_steps"]
    assert "0.0.30 api-diff" in chain["artifact_steps"]
    assert (test_home / ".cache/blood-migrate/v0.0.29/api-diff.txt").is_file()
    cached_chain = run(root, 0, "diff", "--from", "0.0.28", "--to", "0.0.30", "--path", str(root), "--offline", "--json")
    assert cached_chain["artifact_steps"] == chain["artifact_steps"]

    native_root = root / "native"
    native_src = native_root / "src"
    native_src.mkdir(parents=True)
    (native_root / "package.blood").write_text(package.replace('"fixture"', '"native_fixture"').replace('"fixture.main"', '"native_fixture.main"'))
    (native_src / "main.blood").write_text("namespace native_fixture\n\npub fn main() -> u64 { 42 }\n")
    native = run(
        native_root, 0, "apply", "--from", "0.0.29", "--to", "0.0.30",
        "--path", str(native_root), "--allow-dirty", "--json",
    )
    assert native["clean"]
    assert 'toolchain: "0.0.30"' in (native_root / "package.blood").read_text()

print("e2e ok: plan, clean apply, dry-run, partial apply, native rewrite, and multi-version artifacts")
