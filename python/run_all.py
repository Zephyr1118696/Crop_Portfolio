"""Run all 11 steps back to back:  python run_all.py"""
import subprocess, sys, glob, os
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "step*.py"))):
    subprocess.run([sys.executable, f], check=True)
