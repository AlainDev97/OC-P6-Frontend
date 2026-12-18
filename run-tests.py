
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
PACKAGE_JSON = PROJECT_ROOT / "package.json"
RESULTS_DIR = PROJECT_ROOT / "test-results"
REPORT_FILE = RESULTS_DIR / "junit.xml"


def detect_project():
    """Detect the project type from package.json."""
    if not PACKAGE_JSON.is_file():
        raise RuntimeError("package.json not found.")

    with PACKAGE_JSON.open(encoding="utf-8") as file:
        package = json.load(file)

    dependencies = {
        **package.get("dependencies", {}),
        **package.get("devDependencies", {}),
    }

    if "jest" not in dependencies:
        raise RuntimeError("Jest is not configured.")

    if "test" not in package.get("scripts", {}):
        raise RuntimeError("No test script found.")

    if "@nestjs/core" in dependencies:
        return "NestJS"

    if "react" in dependencies:
        return "React"

    raise RuntimeError("Unsupported project type.")


def check_dependencies():
    """Check that Node.js and npm are available."""
    if not shutil.which("node"):
        raise RuntimeError("Node.js is not installed.")

    npm_command = "npm.cmd" if os.name == "nt" else "npm"
    npm_path = shutil.which(npm_command)

    if not npm_path:
        raise RuntimeError("npm is not installed.")

    return npm_path


def clean_results():
    """Remove previous test reports."""
    if RESULTS_DIR.exists():
        shutil.rmtree(RESULTS_DIR)

    RESULTS_DIR.mkdir(parents=True)


def install_dependencies(npm):
    """Install dependencies if required."""
    node_modules = PROJECT_ROOT / "node_modules"

    required_packages = ["jest", "jest-junit"]

    dependencies_available = all(
        (node_modules / package / "package.json").is_file()
        for package in required_packages
    )

    if not dependencies_available:
        print("Installing dependencies...", flush=True)

        subprocess.run(
            [npm, "ci"],
            cwd=PROJECT_ROOT,
            check=True,
        )


def run_tests(npm):
    """Run Jest and generate a JUnit XML report."""
    environment = os.environ.copy()

    environment["CI"] = "true"
    environment["JEST_JUNIT_OUTPUT_DIR"] = str(RESULTS_DIR)
    environment["JEST_JUNIT_OUTPUT_NAME"] = "junit.xml"

    result = subprocess.run(
        [
            npm,
            "test",
            "--",
            "--ci",
            "--runInBand",
            "--reporters=default",
            "--reporters=jest-junit",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
    )

    return result.returncode


def main():
    try:
        project_type = detect_project()
        npm = check_dependencies()

        print(f"Detected project: {project_type}", flush=True)

        clean_results()
        install_dependencies(npm)

        print("Running unit tests...", flush=True)

        exit_code = run_tests(npm)

        if REPORT_FILE.is_file():
            print(f"JUnit report: {REPORT_FILE}")
        else:
            print("Error: JUnit report was not generated.")
            return exit_code or 1

        if exit_code == 0:
            print("All tests passed.")
        else:
            print("Tests failed.")

        return exit_code

    except subprocess.CalledProcessError as error:
        print(f"Command failed: {error}", file=sys.stderr)
        return error.returncode

    except (RuntimeError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
