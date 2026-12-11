"""Pinned Sieve weights and ONNX Runtime Web, downloaded as data, never npm-installed."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_AI_RUNTIME = ROOT / '_runtime' / 'photo-ai'
VERSION = 'sieve-0.14.0-w5810'
MODEL_URL = 'https://github.com/Phineas1500/sieve-ai-image-detector/releases/download/v0.14.0/w5810_best_fp16.onnx'
MODEL_SHA256 = '8392faaf0191c339ed76cf68861b1f4fac15da67e8669fa222e3181c59b2d748'
MODEL_BYTES = 43772286
ORT_VERSION = '1.22.0'
ORT_URL = f'https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-{ORT_VERSION}.tgz'
ORT_INTEGRITY = 'Ud/+EBo6mhuaQWt/OjaOk0iNWjXqJoeeMFr6xQEERZdIZH2OWpGzuujz7lfuOBjUa6TEE/sc4nb7Da5dNL34fg=='
ORT_FILES = ('ort.webgpu.min.js', 'ort-wasm-simd-threaded.jsep.mjs', 'ort-wasm-simd-threaded.jsep.wasm')
FILES = ORT_FILES + ('model.onnx',)
MANIFEST = 'photo-ai-manifest.json'


def ai_runtime_assets(directory):
    directory = Path(directory)
    path = directory / MANIFEST
    if directory.is_symlink() or not path.is_file() or path.is_symlink():
        raise ValueError('Сначала выполните python3 -m media_strazh prepare-photo-ai.')
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or not isinstance(data.get('files'), dict):
        raise ValueError('Манифест детектора генерации повреждён.')
    if (data.get('version') != VERSION or data.get('model_sha256') != MODEL_SHA256
            or data.get('ort_integrity') != ORT_INTEGRITY or set(data.get('files', {})) != set(FILES)):
        raise ValueError('Версия детектора генерации не совпадает; повторите prepare-photo-ai.')
    assets = {MANIFEST: path}
    for name in FILES:
        asset = directory / name
        if not asset.is_file() or asset.is_symlink() or hashlib.sha256(asset.read_bytes()).hexdigest() != data['files'][name]:
            raise ValueError(f'Детектор генерации повреждён: {name}.')
        assets[name] = asset
    if assets['model.onnx'].stat().st_size != MODEL_BYTES or data['files']['model.onnx'] != MODEL_SHA256:
        raise ValueError('Контрольная сумма модели генерации не совпадает.')
    for name in ('SIEVE-LICENSE.txt', 'COMMUNITY-FORENSICS-LICENSE.txt', 'ONNX-RUNTIME-LICENSE.txt', 'ONNX-THIRD-PARTY-NOTICES.txt', 'PHOTO-AI-NOTICE.txt'):
        assets[name] = ROOT / 'third_party' / name
    return assets


def prepare_ai_runtime(directory=DEFAULT_AI_RUNTIME, archive_path=None, model_path=None):
    directory = Path(directory)
    if directory.is_symlink():
        raise ValueError('Каталог детектора содержит символическую ссылку.')
    directory = directory.resolve()
    if directory == ROOT or ROOT.is_relative_to(directory) or (directory.is_relative_to(ROOT) and directory.relative_to(ROOT).parts[0] != '_runtime'):
        raise ValueError('Используйте отдельный каталог _runtime для детектора генерации.')
    if archive_path is None and model_path is None:
        try:
            assets = ai_runtime_assets(directory)
            return {'version': VERSION, 'cached': True, 'bytes': sum(p.stat().st_size for p in assets.values())}
        except (ValueError, OSError):
            pass
    if archive_path:
        with Path(archive_path).open('rb') as handle:
            data = handle.read(30_000_001)
    else:
        with urlopen(ORT_URL, timeout=90) as response:
            data = response.read(30_000_001)
    if len(data) > 30_000_000 or base64.b64encode(hashlib.sha512(data).digest()).decode() != ORT_INTEGRITY:
        raise ValueError('Контрольная сумма SHA-512 ONNX Runtime не совпадает.')
    contents = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for name in ORT_FILES:
            member = archive.getmember('package/dist/' + name)
            if not member.isfile() or member.size > 25_000_000:
                raise ValueError('Недопустимый файл ONNX Runtime.')
            contents[name] = archive.extractfile(member).read()
    if model_path:
        with Path(model_path).open('rb') as handle:
            model = handle.read(MODEL_BYTES + 1)
    else:
        with urlopen(MODEL_URL, timeout=120) as response:
            model = response.read(MODEL_BYTES + 1)
    if len(model) != MODEL_BYTES or hashlib.sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError('Контрольная сумма SHA-256 модели генерации не совпадает.')
    contents['model.onnx'] = model
    directory.mkdir(parents=True, exist_ok=True)
    for name in (*FILES, MANIFEST):
        if (directory / name).is_symlink():
            raise ValueError('Каталог детектора содержит символическую ссылку.')
    for name, value in contents.items():
        (directory / name).write_bytes(value)
    (directory / MANIFEST).write_text(json.dumps({
        'version': VERSION, 'model_sha256': MODEL_SHA256, 'ort_version': ORT_VERSION,
        'ort_integrity': ORT_INTEGRITY,
        'files': {name: hashlib.sha256(value).hexdigest() for name, value in contents.items()}}, indent=2))
    assets = ai_runtime_assets(directory)
    return {'version': VERSION, 'cached': False, 'bytes': sum(p.stat().st_size for p in assets.values())}
