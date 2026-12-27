"""End-to-end checks. Supply the original archive for the instrument comparison."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, help="local TELEX_raw.zip from Zenodo 17048214")
    parser.add_argument("--santis",type=Path,help="directory of the verified current excerpt and camera MP4")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONOPTIMIZE="0")
    def run(name, *argv):
        subprocess.run([sys.executable, "-B", name, *argv], cwd=root, env=env, check=True)

    run("build.py")
    run("verify.py")
    run("clouds.py")
    run("points.py")
    run("leader_check.py")
    run("leader_study.py")
    run("radius_check.py")
    run("tilt_check.py")
    run("wire_check.py")
    run("segments_check.py")
    run("segments_study.py")
    run("frozen.py")
    run("forks_check.py")
    run("forks_study.py")
    run("forks_score.py")
    run("rotation.py")
    run("frame_check.py")
    run("persistence_check.py")
    run("persistence_study.py")
    run("persistence_score.py")
    run("direction_check.py")
    run("direction_study.py")
    run("direction_score.py")
    run("internal_check.py")
    run("flow_check.py")
    run("capacitance_check.py")
    run("ray_check.py")
    run("internal_study.py")
    run("internal_score.py")
    run("heidler.py")
    if args.santis:
        here = args.santis.resolve()
        run("current.py",here)
        run("pulse_report.py")
        run("camera.py",here/"Santis-observation.mp4")
        run("camera_report.py",here/"Santis-observation.mp4")
    else:
        run("current.py")
        print("Säntis instrument data skipped. Supply --santis DIRECTORY to include it.")
    if args.archive:
        run("telex.py", args.archive.resolve())
        run("diagnose.py", args.archive.resolve())
        run("distinguish.py")
        run("report.py")
    else:
        print("Balloon comparison skipped. Supply a local copy of TELEX_raw.zip to include it.")

if __name__ == "__main__":
    check()
