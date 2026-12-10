"""Fault-injection study: plant one known bug at a time and see which tests fail.

Clone the three project repositories next to this one, then run from this
repository's root:

    python scripts/fault_injection.py ..

Each fault is a single text substitution in a temporary copy of the project.
A fault is "detected" when at least one test fails.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

FAULTS = {
    "airfoil-panel-method": [
        ("P1", "Vortex panel tangential velocity sign flipped", "panelmethod/solver.py",
         "uv_l = beta / (2 * np.pi)", "uv_l = -beta / (2 * np.pi)"),
        ("P2", "Kutta condition right-hand side set to zero", "panelmethod/solver.py",
         "b[n] = -((vinf", "b[n] = 0 * -((vinf"),
        ("P3", "Self-induced angle on own panel 0 instead of pi", "panelmethod/solver.py",
         "beta = np.where(on_panel, np.pi, beta)", "beta = np.where(on_panel, 0.0, beta)"),
        ("P4", "Cp computed from speed instead of speed squared", "panelmethod/solver.py",
         "cp = 1.0 - vt**2", "cp = 1.0 - vt"),
        ("P5", "NACA thickness coefficient typo (0.2969 -> 0.2696)", "panelmethod/geometry.py",
         "0.2969 * np.sqrt(x)", "0.2696 * np.sqrt(x)"),
    ],
    "wing-beam-fem": [
        ("B1", "Mass matrix diagonal 156 -> 150", "beamfem/fem.py",
         "[156, 22 * L, 54, -13 * L]", "[150, 22 * L, 54, -13 * L]"),
        ("B2", "Stiffness rotational term 4L^2 -> 3L^2", "beamfem/fem.py",
         "[6 * L, 4 * L**2, -6 * L, 2 * L**2]", "[6 * L, 3 * L**2, -6 * L, 2 * L**2]"),
        ("B3", "Load integration with 1 Gauss point instead of 6", "beamfem/fem.py",
         "leggauss(6)", "leggauss(1)"),
        ("B4", "Root slope left free (pinned, not clamped)", "beamfem/fem.py",
         "np.arange(2, self.ndof)", "np.arange(1, self.ndof)"),
        ("B5", "Frequency returned in rad/s, labeled Hz", "beamfem/fem.py",
         "return omega / (2 * np.pi), w, full", "return omega, w, full"),
    ],
    "aircraft-performance": [
        ("A1", "Lapse rate sign flipped", "acperf/atmosphere.py",
         "LAPSE = -0.0065", "LAPSE = 0.0065"),
        ("A2", "Gas constant typo (287.05287 -> 287.5287)", "acperf/atmosphere.py",
         "R_AIR = 287.05287", "R_AIR = 287.5287"),
        ("A3", "Oswald efficiency dropped from K", "acperf/performance.py",
         "1.0 / (np.pi * self.e * self.AR)", "1.0 / (np.pi * self.AR)"),
        ("A4", "Minimum power speed factor 3^(1/4) -> 3^(1/2)", "acperf/performance.py",
         "/ 3 ** 0.25", "/ 3 ** 0.5"),
        ("A5", "Constant-speed range replaced by Breguet log form", "acperf/performance.py",
         "2 * self.LD_max * (np.arctan(W0 * r) - np.arctan(W1 * r))",
         "self.LD_max * np.log(W0 / W1)"),
    ],
}


def run_tests(repo: pathlib.Path):
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider"],
                         cwd=repo, capture_output=True, text=True)
    text = out.stdout + out.stderr
    failed = re.search(r"(\d+) failed", text)
    passed = re.search(r"(\d+) passed", text)
    errors = re.search(r"(\d+) error", text)
    names = sorted({m.split("[")[0] for m in re.findall(r"^(?:FAILED|ERROR) \S+::(\S+)", text, re.M)})
    n_fail = (int(failed.group(1)) if failed else 0) + (int(errors.group(1)) if errors else 0)
    return n_fail, int(passed.group(1)) if passed else 0, names


def main(base: pathlib.Path):
    rows = []
    for project, faults in FAULTS.items():
        src = base / project
        f0, p0, _ = run_tests(src)
        p0 += f0
        if f0:
            raise SystemExit(f"{project}: baseline has failing tests")
        for fid, desc, rel, old, new in faults:
            with tempfile.TemporaryDirectory() as tmp:
                dst = pathlib.Path(tmp) / project
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns("figures", "__pycache__"))
                path = dst / rel
                code = path.read_text()
                if code.count(old) != 1:
                    raise SystemExit(f"{fid}: pattern must occur exactly once")
                path.write_text(code.replace(old, new))
                failed, passed, names = run_tests(dst)
            rows.append({"id": fid, "project": project, "fault": desc,
                         "tests_failed": failed, "tests_total": p0,
                         "caught_by": names,
                         "detected": failed > 0})
            print(f"{fid:3s} {desc:55s} failed {failed:2d}/{p0}")
    out = pathlib.Path("figures") / "fault_injection.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows, indent=2))
    n_det = sum(r["detected"] for r in rows)
    print(f"\nDetected {n_det} of {len(rows)} planted faults")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "..").resolve())
