from pathlib import Path
import os, subprocess
def processes():
 import csv
 program = Path(os.environ['SystemRoot']) / 'System32' / 'tasklist.exe'
 scan = subprocess.run([str(program), '/FI', 'IMAGENAME eq LimbusCompany.exe', '/FO', 'CSV', '/NH'],
                       capture_output=True, timeout=5, check=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
 rows = csv.reader(scan.stdout.decode('ascii', 'replace').splitlines())
 return {'pids': [int(row[1]) for row in rows if len(row) >= 2 and
                  row[0].lower() == 'limbuscompany.exe' and row[1].isdigit()]}

