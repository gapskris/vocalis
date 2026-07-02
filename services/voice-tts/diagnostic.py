import os
import subprocess
import shutil

def run_diagnostic():
    print("--- Piper Diagnostic ---")
    print(f"Current User: {os.getlogin() if hasattr(os, 'getlogin') else 'unknown'}")
    print(f"PATH: {os.environ.get('PATH')}")
    
    locations = ["piper", "/usr/local/bin/piper", "./piper", "/app/piper"]
    for loc in locations:
        path = shutil.which(loc)
        exists = os.path.exists(loc) if loc.startswith("/") or loc.startswith(".") else False
        print(f"Location '{loc}': which={path}, exists={exists}")
        if exists:
            # Check permissions
            stats = os.stat(loc)
            print(f"  Permissions: {oct(stats.st_mode)}")

    # List /usr/local/bin
    if os.path.exists("/usr/local/bin"):
        print(f"Contents of /usr/local/bin: {os.listdir('/usr/local/bin')[:20]}")

if __name__ == "__main__":
    run_diagnostic()
