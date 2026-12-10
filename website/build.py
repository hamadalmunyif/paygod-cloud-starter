from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
for name in ('dist', 'public', 'out'):
    target = root / name
    target.mkdir(exist_ok=True)
    shutil.copyfile(root / 'index.html', target / 'index.html')
print('Static development preview built; no live API included.')
