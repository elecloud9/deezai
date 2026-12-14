# run_in_sandbox.py - code a model wrote never runs on your computer: it runs in a throwaway container
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

IMAGE = "python:3.13-slim"
LIMITS = ["--rm", "--network", "none",              # no network: it can't phone home or attack anything
          "--read-only", "--tmpfs", "/tmp:size=16m",  # can't change the container, only a small scratch area
          "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
          "--user", "65534:65534",                    # nobody, not root
          "--memory", "256m", "--cpus", "0.5", "--pids-limit", "64"]


def run_untrusted(code, data_dir, seconds=20):
    with tempfile.TemporaryDirectory() as work:
        snippet = Path(work, "snippet.py")
        snippet.write_text(code, encoding="utf-8")
        Path(work).chmod(0o755)                    # the sandbox user ("nobody") may read the code, but nobody may change it
        snippet.chmod(0o644)
        name = f"labmate-sandbox-{uuid.uuid4().hex[:8]}"
        cmd = ["docker", "run", "--name", name, *LIMITS,
               "-v", f"{Path(work).resolve()}:/code:ro",          # the code: read-only
               "-v", f"{Path(data_dir).resolve()}:/data:ro",      # the data it may read: read-only
               IMAGE, "python", "/code/snippet.py"]
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=seconds)   # a list of arguments, never a shell string
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)       # stopping docker run doesn't stop the container
            return "stopped: it took too long"
        out = (done.stdout + done.stderr).strip()
        if done.returncode == 137:
            out += "\nstopped: it ran out of memory"
        elif done.returncode:
            out += f"\n(exit code {done.returncode})"
        return out.strip()


if __name__ == "__main__":
    model_wrote = Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else (
        "lines = open('/data/auth.log').read().splitlines()\n"
        "print(sum(' FAILED ' in l for l in lines), 'failed sign-ins')\n"
        "import socket\n"
        "try:\n    socket.create_connection(('example.org', 80), timeout=3)\nexcept OSError as e:\n    print('network blocked:', type(e).__name__)\n"
        "try:\n    open('/data/auth.log', 'a').write('x')\nexcept OSError as e:\n    print('writing blocked:', e.strerror)\n")
    print(run_untrusted(model_wrote, "lab"))
