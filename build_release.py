import os
import re
import sys
import shutil
import subprocess
import zipfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_DIR / "output"
DIST_DIR = OUTPUT_DIR / "work_tracker.dist"
BUILD_DIR = PROJECT_DIR / "work_tracker.build"
ENTRY = "work_tracker.py"
EXE_NAME = "WorkTracker.exe"
ICON_NAME = "icon.ico"

REQUIRED_FILES = [
    "work_tracker.py",
    "worker.py",
    "tracker_core.py",
    "gui_app.py",
]

def find_venv_python():
    venv_python = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable  # 如果没找到，回退到当前解释器

def read_version() -> str:
    core = PROJECT_DIR / "tracker_core.py"
    if not core.exists():
        return "unknown"
    text = core.read_text(encoding="utf-8")
    m = re.search(r'APP_VERSION\s*=\s*["\']([^"\']+)["\']', text)
    return m.group(1) if m else "unknown"


def run(cmd, cwd=PROJECT_DIR):
    print(">>>", " ".join(str(x) for x in cmd))
    return subprocess.run([str(x) for x in cmd], cwd=str(cwd))


def clean_old(clean_build: bool):
    if DIST_DIR.exists():
        print(f"清理旧输出: {DIST_DIR}")
        shutil.rmtree(DIST_DIR, ignore_errors=True)

    if clean_build and BUILD_DIR.exists():
        print(f"清理旧构建缓存: {BUILD_DIR}")
        shutil.rmtree(BUILD_DIR, ignore_errors=True)


def check_nuitka():
    python_exe = find_venv_python()
    r = subprocess.run(
        [python_exe, "-m", "nuitka", "--version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if r.returncode != 0:
        print("未检测到 Nuitka，请先执行:")
        print("  pip install nuitka zstandard")
        print(r.stdout)
        sys.exit(1)
    first = (r.stdout or "").strip().splitlines()
    if first:
        print("Nuitka:", first[0])


def make_zip(version: str) -> Path:
    zip_name = f"work_tracker_v{version}_for_windows_x64.zip"
    zip_path = OUTPUT_DIR / zip_name

    if zip_path.exists():
        zip_path.unlink()

    print(f"压缩发布包: {zip_path}")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(DIST_DIR):
            for fn in files:
                full = Path(root) / fn
                arc = full.relative_to(DIST_DIR)
                zf.write(full, arc.as_posix())
    return zip_path


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024.0
    return f"{n:.1f} GB"


def open_folder(path: Path):
    try:
        if os.name == "nt":
            os.startfile(str(path))
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as e:
        print(f"无法自动打开目录: {e}")


def main():
    clean_build = "--clean" in sys.argv[1:]
    version = read_version()

    print(f"项目目录: {PROJECT_DIR}")
    print(f"版本: {version}")

    missing = [f for f in REQUIRED_FILES if not (PROJECT_DIR / f).exists()]
    if missing:
        print("缺少必需文件:")
        for f in missing:
            print(" -", f)
        sys.exit(1)

    icon_exists = (PROJECT_DIR / ICON_NAME).exists()
    if not icon_exists:
        print(f"警告: 未找到 {ICON_NAME}，将继续打包但不设置图标。")

    check_nuitka()
    clean_old(clean_build)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    python_exe = find_venv_python()
    cmd = [
        python_exe, "-m", "nuitka",
        "--standalone",
        "--windows-console-mode=disable",
        "--enable-plugin=pyside6",
        "--follow-import-to=gui_app,worker,tracker_core",
        f"--output-dir={OUTPUT_DIR}",
        f"--output-filename={EXE_NAME}",
        "--no-deployment-flag=self-execution",
    ]

    if icon_exists:
        cmd += [
            f"--windows-icon-from-ico={ICON_NAME}",
            f"--include-data-files={ICON_NAME}={ICON_NAME}",
        ]

    cmd.append(ENTRY)

    r = run(cmd)
    if r.returncode != 0:
        print("打包失败，Nuitka 返回码:", r.returncode)
        sys.exit(r.returncode)

    exe_path = DIST_DIR / EXE_NAME
    if not exe_path.exists():
        print(f"打包结束但未找到: {exe_path}")
        print("请检查 Nuitka 输出目录。")
        sys.exit(1)

    print(f"打包完成: {exe_path}")
    print(f"exe 大小: {human_size(exe_path.stat().st_size)}")

    if "--skip-zip" not in sys.argv[1:]:
        zip_path = make_zip(version)
        print(f"发布包: {zip_path}")
        print(f"发布包大小: {human_size(zip_path.stat().st_size)}")

    print("完成。分发时请发布整个 work_tracker.dist 目录或生成的 zip。")

    if "--no-open" not in sys.argv[1:]:
        print(f"打开输出目录: {OUTPUT_DIR}")
        open_folder(OUTPUT_DIR)


if __name__ == "__main__":
    main()