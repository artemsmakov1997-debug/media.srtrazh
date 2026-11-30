"""Pinned, integrity-checked official MediaPipe distribution; no npm scripts."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PHOTO_RUNTIME = ROOT / '_runtime' / 'face-mesh'
VERSION = '0.4.1633559619'
URL = f'https://registry.npmjs.org/@mediapipe/face_mesh/-/face_mesh-{VERSION}.tgz'
INTEGRITY = 'Vc8cdjxS5+O2gnjWH9KncYpUCVXT0h714KlWAsyqJvJbIgUJBqpppbIx8yWcAzBDxm/5cYSuBI5p5ySIPxzcEg=='
FILES = ('face_mesh.js','face_mesh.binarypb','face_mesh_solution_packed_assets_loader.js',
         'face_mesh_solution_packed_assets.data','face_mesh_solution_simd_wasm_bin.js',
         'face_mesh_solution_simd_wasm_bin.wasm','face_mesh_solution_wasm_bin.js',
         'face_mesh_solution_wasm_bin.wasm','face_mesh_solution_simd_wasm_bin.data')
MANIFEST = 'photo-runtime-manifest.json'


def photo_runtime_assets(directory):
    directory = Path(directory)
    manifest_path = directory / MANIFEST
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError('Сначала выполните python3 -m media_strazh prepare-photo.')
    manifest = json.loads(manifest_path.read_text())
    if manifest.get('version') != VERSION or manifest.get('archive_sha512') != INTEGRITY or set(manifest.get('files', {})) != set(FILES):
        raise ValueError('Версия модели фото не совпадает; повторите prepare-photo.')
    assets = {MANIFEST: manifest_path}
    for name in FILES:
        path = directory / name
        if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != manifest['files'][name]:
            raise ValueError(f'Модель фото повреждена: {name}; повторите prepare-photo.')
        assets[name] = path
    assets['LICENSE.txt'] = ROOT / 'third_party' / 'MEDIAPIPE-LICENSE.txt'
    assets['NOTICE.txt'] = ROOT / 'third_party' / 'MEDIAPIPE-NOTICE.txt'
    return assets


def prepare_photo_runtime(directory=DEFAULT_PHOTO_RUNTIME, archive_path=None):
    directory = Path(directory).resolve()
    if directory == ROOT or ROOT.is_relative_to(directory):
        raise ValueError('Используйте отдельный каталог модели фото.')
    if directory.is_relative_to(ROOT) and directory.relative_to(ROOT).parts[0] != '_runtime':
        raise ValueError('Внутри репозитория используйте каталог _runtime.')
    if archive_path is None:
        try:
            assets = photo_runtime_assets(directory)
            return {'version': VERSION, 'directory': str(directory), 'cached': True, 'bytes': sum(p.stat().st_size for p in assets.values())}
        except (ValueError, OSError):
            pass
        with urlopen(URL, timeout=60) as response:
            data = response.read(25_000_001)
    else:
        with Path(archive_path).open('rb') as handle:
            data = handle.read(25_000_001)
    if len(data) > 25_000_000 or base64.b64encode(hashlib.sha512(data).digest()).decode() != INTEGRITY:
        raise ValueError('Контрольная сумма SHA-512 модели фото не совпадает.')
    contents = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for name in FILES:
            member = archive.getmember('package/' + name)
            if not member.isfile() or member.size > 12_000_000:
                raise ValueError('Недопустимый файл модели фото.')
            contents[name] = archive.extractfile(member).read()
    directory.mkdir(parents=True, exist_ok=True)
    for name, value in contents.items():
        target = directory / name
        if target.is_symlink():
            raise ValueError('Каталог модели фото содержит символическую ссылку.')
        target.write_bytes(value)
    manifest_path = directory / MANIFEST
    if manifest_path.is_symlink():
        raise ValueError('Каталог модели фото содержит символическую ссылку.')
    manifest_path.write_text(json.dumps({'version': VERSION, 'archive_sha512': INTEGRITY,
        'files': {name: hashlib.sha256(value).hexdigest() for name, value in contents.items()}}, indent=2))
    assets = photo_runtime_assets(directory)
    return {'version': VERSION, 'directory': str(directory), 'cached': False, 'bytes': sum(p.stat().st_size for p in assets.values())}
