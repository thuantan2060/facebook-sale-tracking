#!/usr/bin/env python3
"""
Install BMAD tools and skills after cloning the boilerplate.
Installs based on project type:
  - ALL projects: common skills
  - software: + typescript skills
  - embedded: + embedded/robot skills

Usage:
    python3 install-bmad-and-skills.py <project-type>

    project-type: software | embedded
"""

import subprocess
import sys
import os

def run_command(cmd, cwd=None):
    """Run command and handle interactive input."""
    print(f"Running: {cmd}")
    process = subprocess.Popen(
        cmd,
        shell=True,
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    enter_count = 0
    
    for line in process.stdout:
        print(line, end='')
        
        if 'Press Enter' in line or 'press enter' in line or 'Continue?' in line:
            if enter_count < 2:
                process.stdin.write('\n')
                process.stdin.flush()
                enter_count += 1
    
    process.wait()
    return process.returncode

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 install-bmad-and-skills.py <project-type>")
        print("  project-type: software | embedded")
        sys.exit(1)
    
    project_type = sys.argv[1].lower()
    if project_type not in ('software', 'embedded'):
        print(f"Unknown project type: {project_type}")
        print("Use: software | embedded")
        sys.exit(1)
    
    # Get repo root (parent of .hermes)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)  # scripts/ is inside the repo
    
    print(f"Project type: {project_type}")
    print(f"Installing in: {repo_root}")
    print("=" * 50)
    
    # Step 1: BMAD install (common to all)
    print("\n[1/3] Installing BMAD core...")
    cmd1 = (
        "npx bmad-method install --yes --modules bmm --tools claude-code,github-copilot "
        '--set bmm.project_knowledge="{project_root}/docs,{project_root}/.knowledge-base" '
        '--set bmm.user_name=TanNT'
    ).format(project_root=repo_root)
    
    rc = run_command(cmd1, cwd=repo_root)
    if rc != 0:
        print(f"Warning: BMAD install returned code {rc}")
    
    # Step 2: Common skills (ALL project types)
    print("\n[2/3] Installing common skills...")
    cmd2 = (
        "npx skills add https://github.com/bmad-labs/skills --yes "
        "--agent claude-code --agent github-copilot "
        "--skill bmad-auto --skill github-sync --skill load-docs "
        "--skill manual-testing --skill release-please --skill ultrathink-protocol"
    )
    rc = run_command(cmd2, cwd=repo_root)
    if rc != 0:
        print(f"Warning: common skills install returned code {rc}")
    
    # Step 3: Type-specific skills
    if project_type == 'software':
        print("\n[3/3] Installing software system skills...")
        cmd3 = (
            "npx skills add https://github.com/bmad-labs/skills --yes "
            "--agent claude-code --agent github-copilot "
            "--skill typescript-clean-code --skill typescript-e2e-testing --skill typescript-unit-testing"
        )
    elif project_type == 'embedded':
        print("\n[3/3] Installing embedded/robot skills...")
        cmd3 = (
            "npx skills add https://github.com/bmad-labs/skills --yes "
            "--agent claude-code --agent github-copilot "
            "--skill cpp-embedded --skill cv-detection --skill gazebo-sim "
            "--skill isaac-rl --skill nav-slam --skill ros2-design --skill ros2-dev"
        )
    
    rc = run_command(cmd3, cwd=repo_root)
    if rc != 0:
        print(f"Warning: type-specific skills install returned code {rc}")
    
    print("\n" + "=" * 50)
    print(f"Installation complete for {project_type} project!")

if __name__ == "__main__":
    main()