#!/usr/bin/env python3
"""
Install BMAD tools and skills after cloning the boilerplate.
Handles interactive prompts by sending Enter twice.
"""

import subprocess
import sys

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
    
    output = []
    enter_count = 0
    
    for line in process.stdout:
        print(line, end='')
        output.append(line)
        
        # Detect when we need to send Enter
        # The install command typically asks for:
        # 1. Confirmation prompt
        # 2. Another confirmation or path prompt
        if 'Press Enter' in line or 'press enter' in line or 'Continue?' in line:
            if enter_count < 2:
                process.stdin.write('\n')
                process.stdin.flush()
                enter_count += 1
    
    process.wait()
    return process.returncode

def main():
    project_root = sys.argv[1] if len(sys.argv) > 1 else '.'
    
    print(f"Installing BMAD in: {project_root}")
    print("=" * 50)
    
    # Step 1: Install BMAD
    print("\n[1/4] Installing BMAD core...")
    cmd1 = (
        "npx bmad-method install --yes --modules bmm "
        "--tools claude-code,github-copilot "
        '--set bmm.project_knowledge="{project-root}/docs,{project-root}/.knowledge-base" '
        '--set bmm.user_name=TanNT'
    ).format(**{"{project-root}": project_root})
    
    rc = run_command(cmd1, cwd=project_root)
    if rc != 0:
        print(f"Warning: BMAD install returned code {rc}")
    
    # Step 2: Install common skills
    print("\n[2/4] Installing common skills...")
    cmd2 = (
        "npx skills add https://github.com/bmad-labs/skills --yes "
        "--agent claude-code --agent github-copilot "
        "--skill bmad-auto --skill github-sync --skill load-docs "
        "--skill manual-testing --skill release-please --skill ultrathink-protocol"
    )
    rc = run_command(cmd2, cwd=project_root)
    if rc != 0:
        print(f"Warning: common skills install returned code {rc}")
    
    # Step 3: Install software system skills
    print("\n[3/4] Installing software system skills...")
    cmd3 = (
        "npx skills add https://github.com/bmad-labs/skills --yes "
        "--agent claude-code --agent github-copilot "
        "--skill typescript-clean-code --skill typescript-e2e-testing --skill typescript-unit-testing"
    )
    rc = run_command(cmd3, cwd=project_root)
    if rc != 0:
        print(f"Warning: software skills install returned code {rc}")
    
    # Step 4: Install embedded/robot skills (optional, only if firmware folder exists)
    firmware_path = f"{project_root}/firmware"
    try:
        import os
        if os.path.isdir(firmware_path):
            print("\n[4/4] Installing embedded/robot skills...")
            cmd4 = (
                "npx skills add https://github.com/bmad-labs/skills --yes "
                "--agent claude-code --agent github-copilot "
                "--skill cpp-embedded --skill cv-detection --skill gazebo-sim "
                "--skill isaac-rl --skill nav-slam --skill ros2-design --skill ros2-dev"
            )
            rc = run_command(cmd4, cwd=project_root)
            if rc != 0:
                print(f"Warning: embedded skills install returned code {rc}")
        else:
            print("\n[4/4] Skipping embedded skills (no firmware/ folder)")
    except Exception as e:
        print(f"Warning: could not check firmware folder: {e}")
    
    print("\n" + "=" * 50)
    print("Installation complete!")

if __name__ == "__main__":
    main()