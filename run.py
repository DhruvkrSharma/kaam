"""Run Kaam and the TTS harness the same way on Windows, macOS and Linux.

    python run.py              start the demo at http://localhost:8000
    python run.py export       build a shareable site (uses Sarvam credits)
    python run.py test         run the offline tests (no API key needed)
    python run.py generate     generate audio (needs preview access)
    python run.py score        score the generated audio
    python run.py hooks        install the secrecy git hooks
"""
import hashlib
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQUIREMENTS = ROOT / "requirements.txt"
INSTALLED = VENV / ".requirements.sha256"
COMMANDS = {
    "export": ["release.py"],
    "settings": ["settings.py"],
    "demo": ["-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--no-proxy-headers", "--port", "8000"],
    "test": ["-m", "pytest", "-q", "tests"],
    "generate": ["tts-eval/generate.py"],
    "score": ["tts-eval/score.py"],
}


def install() -> None:
    """Create .venv and install the requirements, again only when they change."""
    if not PYTHON.exists():
        print("Creating .venv ...", flush=True)
        venv.create(VENV, with_pip=True)
    digest = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    if not INSTALLED.exists() or INSTALLED.read_text() != digest:
        print("Installing requirements (this can take a minute) ...", flush=True)
        subprocess.run([str(PYTHON), "-m", "pip", "install", "-q", "-r", str(REQUIREMENTS)], check=True)
        INSTALLED.write_text(digest)


def require_api_key() -> None:
    """Create .env if needed, and stop early when there is no API key."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        shutil.copy(ROOT / ".env.example", env_file)
        print("Created .env from .env.example")
    if os.environ.get("SARVAM_API_KEY"):
        return
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "SARVAM_API_KEY" and value.strip() not in ("", "your_sarvam_api_key_here"):
            return
    sys.exit(f"Add your SARVAM_API_KEY to {env_file}, then run this again.")


def find_bash() -> str | None:
    """On Windows, return the bash that ships with Git, not the WSL launcher."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    for folder in Path(git).resolve().parents if git else []:
        if (folder / "bin" / "bash.exe").exists():
            return str(folder / "bin" / "bash.exe")
    return None


def main() -> None:
    command, *extra = sys.argv[1:] or ["demo"]
    if command.startswith("--port"):  # `python run.py --port 8001`
        command, extra = "demo", sys.argv[1:]
    if command != "hooks" and command not in COMMANDS:
        sys.exit(__doc__)

    env = dict(os.environ, PYTHONUTF8="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    bash = find_bash()
    if bash:
        env["PATH"] = os.path.dirname(bash) + os.pathsep + env.get("PATH", "")

    if command == "hooks":
        if not bash:
            sys.exit("bash was not found. Install Git, then run this again.")
        args = [bash, "tts-eval/hooks/install.sh"]
    else:
        install()
        if command == "demo":
            env["KAAM_LOCAL"] = "1"
            if not (ROOT / ".env").exists():
                shutil.copy(ROOT / ".env.example", ROOT / ".env")
            port = subprocess.check_output([str(PYTHON),"settings.py","--port"],cwd=ROOT,text=True).strip()
            COMMANDS["demo"][-1]=port
            if any(a=="--port" or a.startswith("--port=") for a in extra):
                COMMANDS["demo"]=COMMANDS["demo"][:-2]
        elif command not in ("test","settings","export"):
            require_api_key()
        args = [str(PYTHON), *COMMANDS[command]]

    sys.exit(subprocess.run([*args, *extra], cwd=ROOT, env=env).returncode)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
