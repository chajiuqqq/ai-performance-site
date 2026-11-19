"""Copy report evidence from a deployment checkout into the static archive."""
import argparse
import re
from pathlib import Path

from catalog import DEPLOYMENTS, IMAGES

ARCHIVE = Path(__file__).parent / 'public' / 'evidence'
DATA = re.compile(r'(?:decode|prefill)(?:-[\w.-]+)?\.json|samples\.csv|gpu-telemetry\.csv|context-table\.txt')
IP = re.compile(r'(?<![\w./-])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])(?:\.\d{1,3}){2})(?![\w./])')
CREDENTIAL = re.compile(r'(?im)(?:^\s*(?:[\w-]*[-_])?(?:password|api[-_]?key|auth[-_]?token|secret)\s*[:=]\s*["\']?[A-Za-z0-9_/-]{8,}|\b(?:(?:ghp_|glpat-|sk-)[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{24,})|\bBearer\s+[A-Za-z0-9_.-]{16,})')


def clean(value):
    for alias, original in DEPLOYMENTS.items():
        value = value.replace(original, alias)
    value = IP.sub('benchmark-host.invalid', value)
    value = re.sub(r'\b(?:pindev|devv)@', 'user@', value)
    value = re.sub(r'/home/(?:pindev|devv|dev)(?=/)', '/home/user', value)
    value = re.sub(r'\bGPU-[A-Fa-f0-9-]{36}\b', 'GPU-REDACTED', value)
    return re.sub(r'\b(?:aiserver03|aitopatom-ae7f)\b', 'benchmark-node', value)


def import_archive(root):
    selected = {Path(path) for _, path, _ in IMAGES.values()}
    for alias, directory in DEPLOYMENTS.items():
        for source in (root / directory).rglob('*'):
            if not source.is_file() or source.is_symlink():
                continue
            rel = source.relative_to(root / directory)
            if (source.suffix == '.md' or DATA.fullmatch(source.name)
                    or source.name in {'config.json', 'resolved-profile.json', 'hardware.txt'}
                    or (len(rel.parts) == 1 and source.name == 'compose.yaml')):
                selected.add(Path(alias) / rel)
    selected.add(Path('model-weight-kv-size-comparison.md'))
    for rel in sorted(selected):
        source = root / DEPLOYMENTS.get(rel.parts[0], rel.parts[0]) / Path(*rel.parts[1:])
        target = ARCHIVE / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel.suffix == '.png':
            target.write_bytes(source.read_bytes())
        else:
            value = clean(source.read_text(encoding='utf-8', errors='replace'))
            if CREDENTIAL.search(value):
                raise ValueError(f'检查疑似凭据后再导入 {rel}')
            target.write_text(value, encoding='utf-8')
    print(f'Imported {len(selected)} report and evidence files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('deployments', type=Path)
    import_archive(parser.parse_args().deployments.resolve(strict=True))
