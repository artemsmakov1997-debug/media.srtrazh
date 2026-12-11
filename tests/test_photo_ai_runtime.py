"""Integrity failures cannot silently ship another model or arbitrary archive files."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from media_strazh import photo_ai_runtime as ai
from media_strazh.publishing import build_site
from media_strazh.storage import Store
from browser_fixtures import runtime_fixture
from media_strazh.collector import collect_once
from media_strazh.sources import SOURCES
from test_collector import FakeNetwork, NOW


class PhotoAIRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.directory=self.root/'runtime';self.archive=self.root/'ort.tgz';self.model=self.root/'fixture.onnx'
        self.model.write_bytes(b'opaque test model, never executed')
        with tarfile.open(self.archive,'w:gz') as archive:
            for name in ai.ORT_FILES:
                value=('verified runtime '+name).encode();member=tarfile.TarInfo('package/dist/'+name);member.size=len(value);archive.addfile(member,io.BytesIO(value))
            value=b'bad();';member=tarfile.TarInfo('package/postinstall.js');member.size=len(value);archive.addfile(member,io.BytesIO(value))
        values={'ORT_INTEGRITY':base64.b64encode(hashlib.sha512(self.archive.read_bytes()).digest()).decode(),
                'MODEL_SHA256':hashlib.sha256(self.model.read_bytes()).hexdigest(),'MODEL_BYTES':self.model.stat().st_size}
        self.patch=patch.multiple(ai,**values);self.patch.start();self.addCleanup(self.patch.stop)

    def prepare(self):return ai.prepare_ai_runtime(self.directory,self.archive,self.model)

    def test_hashes_checked_before_writes(self):
        self.archive.write_bytes(b'corrupted archive')
        with self.assertRaisesRegex(ValueError,'SHA-512'):self.prepare()
        self.assertFalse(self.directory.exists())

    def test_model_hash_and_length_checked_before_writes(self):
        self.model.write_bytes(b'changed test model')
        with self.assertRaisesRegex(ValueError,'SHA-256'):self.prepare()
        self.assertFalse(self.directory.exists())

    def test_allowlist_and_verified_cache(self):
        self.prepare();self.assertEqual({p.name for p in self.directory.iterdir()},set(ai.FILES)|{ai.MANIFEST})
        with patch.object(ai,'urlopen',side_effect=AssertionError('No network for valid cache')):
            self.assertTrue(ai.prepare_ai_runtime(self.directory)['cached'])

    def test_changed_runtime_or_model_is_rejected(self):
        self.prepare();(self.directory/ai.ORT_FILES[0]).write_bytes(b'tampered')
        with self.assertRaises(ValueError):ai.ai_runtime_assets(self.directory)
        self.prepare();(self.directory/'model.onnx').write_bytes(b'other model')
        with self.assertRaises(ValueError):ai.ai_runtime_assets(self.directory)

    def test_manifest_cannot_relabel_another_model(self):
        self.prepare();model=self.directory/'model.onnx';model.write_bytes(b'other model')
        path=self.directory/ai.MANIFEST;value=json.loads(path.read_text());value['files']['model.onnx']=hashlib.sha256(model.read_bytes()).hexdigest();path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):ai.ai_runtime_assets(self.directory)

    def test_symlinks_and_source_overwrite_rejected(self):
        self.directory.mkdir();(self.directory/'model.onnx').symlink_to(self.model)
        before=self.model.read_bytes()
        with self.assertRaisesRegex(ValueError,'символическую'):self.prepare()
        self.assertEqual(self.model.read_bytes(),before)
        with self.assertRaises(ValueError):ai.prepare_ai_runtime(ai.ROOT,self.archive,self.model)
        with self.assertRaises(ValueError):ai.prepare_ai_runtime(ai.ROOT/'media_strazh',self.archive,self.model)

    def test_invalid_manifest_schema_is_rejected(self):
        for value in ([], {'files':[]}):
            self.prepare();(self.directory/ai.MANIFEST).write_text(json.dumps(value))
            with self.assertRaises(ValueError):ai.ai_runtime_assets(self.directory)

    def test_explicit_static_build_includes_only_verified_public_assets(self):
        self.prepare();runtime=runtime_fixture(self.root/'python');site=self.root/'site'
        with Store(self.root/'news.sqlite3') as store:
            collect_once(store,[SOURCES['rt']],client_factory=FakeNetwork(),now=lambda:NOW)
            for _ in range(2):build_site(store,site,runtime_dir=runtime,photo_ai_runtime_dir=self.directory)
        self.assertEqual((site/'vendor/photo_ai/model.onnx').read_bytes(),self.model.read_bytes())
        self.assertIn('MIT',(site/'vendor/photo_ai/SIEVE-LICENSE.txt').read_text())
        self.assertTrue((site/'photo-ai-worker.js').is_file())
        self.assertFalse((site/'tests/fixtures/astronaut.png').exists())
