"""Exercise the Windows launcher with an archive member beyond MAX_PATH."""

import hashlib
import io
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
LONG_MEMBER = "/".join(("runtime", *("nested_" + "a" * 22 for _ in range(6)), "content.txt"))
CONTENTS = b"long path extraction verified"


def test_launcher(source=HERE / "Launcher.cs"):
    with TemporaryDirectory(prefix="Gyro-launcher-") as folder:
        workspace = Path(folder).resolve()
        config = workspace / "ReleaseConfig.cs"
        config.write_text(
            'internal static class ReleaseConfig { public const string Name = "Gyro";'
            ' public const string Tag = "test"; public const string Commit = "fixture";'
            ' public const bool PowerShell = true; }',
            encoding="ascii",
        )
        executable = workspace / "Gyro.exe"
        compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([
            compiler, "/nologo", "/platform:x64", "/reference:System.IO.Compression.dll",
            f"/out:{executable}", source, config,
        ], check=True)

        payload = io.BytesIO()
        with ZipFile(payload, "w") as archive:
            archive.writestr(LONG_MEMBER, CONTENTS)
            archive.writestr("launch.ps1", "Write-Output $env:WORKBENCH_DATA")
        contents = payload.getvalue()
        digest = hashlib.sha256(contents)
        with executable.open("ab") as binary:
            binary.write(contents)
            binary.write(struct.pack("<Q", len(contents)) + digest.digest() + b"CLNWB001")

        home = workspace / ("deep-custom-home-" + "b" * 42)
        install = home / "Gyro" / "versions" / ("fixture-" + digest.hexdigest()[:12])
        installed_file = install / LONG_MEMBER
        assert len(str(installed_file)) > 260
        env = dict(os.environ, CLONETIMER_WORKBENCH_HOME=str(home))
        result = subprocess.run([executable, "--no-browser"], env=env, text=True, encoding="utf-8",
                                capture_output=True, timeout=30)
        assert result.returncode == 0, result.stderr or result.stdout
        assert str(home / "Gyro" / "data") in result.stdout
        assert Path("\\\\?\\" + str(installed_file)).read_bytes() == CONTENTS
        assert (install / ".payload-sha256").read_text() == digest.hexdigest()
        print(f"Verified {len(str(installed_file))}-character extracted path")


if __name__ == "__main__":
    test_launcher()
