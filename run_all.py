from pathlib import Path
import os, subprocess, sys

def main():
    root = Path(__file__).resolve().parent
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    for project in ("maestro_lite", "karimi_mult"):
        print(f"Running {project}", flush=True)
        proc = subprocess.run([sys.executable, "run_all.py"], cwd=root/project, env=env)
        if proc.returncode:
            print(f"{project} failed with exit code {proc.returncode}", file=sys.stderr)
            return proc.returncode
    print("BOTH LOCAL REPRODUCTIONS PASSED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
