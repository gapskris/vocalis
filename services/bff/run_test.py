import subprocess
import sys

with open('test_out2.txt', 'w') as f:
    process = subprocess.Popen([r'..\..\.vocalis_env\Scripts\python.exe', 'verify_all_endpoints.py'], stdout=f, stderr=f)
    process.wait()

print('Done writing to test_out2.txt')
