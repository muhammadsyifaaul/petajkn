import subprocess
import re
import sys

def check():
    p = subprocess.run(['npx.cmd', 'oxlint', '-D', 'no-undef'], cwd='frontend', capture_output=True, text=True, shell=True)
    output = p.stdout + '\n' + p.stderr

    browser_globals = {
        'window', 'document', 'navigator', 'alert', 'console', 'location', 
        'localStorage', 'sessionStorage', 'setTimeout', 'clearTimeout', 
        'setInterval', 'clearInterval', 'fetch', 'Event', 'CustomEvent', 
        'FileReader', 'Blob', 'URL', 'FormData', 'Math', 'Date', 'Intl',
        'URLSearchParams', 'performance'
    }

    matches = re.findall(r"'([^']+)' is not defined", output)
    real_missing = [m for m in matches if m not in browser_globals]

    print("Missing non-browser identifiers:", real_missing)
    if not real_missing:
        print("[PASS] All variables and functions are cleanly defined!")
        return 0
    else:
        print("[FAIL] Missing identifiers found:", real_missing)
        return 1

if __name__ == '__main__':
    sys.exit(check())
