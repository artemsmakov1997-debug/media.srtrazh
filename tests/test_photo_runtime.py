"""Pinned model archive validation and explicit static-site publishing."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from media_strazh import photo_runtime as photo
from media_strazh.publishing import build_site
from media_strazh.storage import Store
from browser_fixtures import runtime_fixture
from media_strazh.collector import collect_once
from media_strazh.sources import SOURCES
from test_collector import FakeNetwork, NOW


class PhotoRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.archive=self.root/'model.tgz'
        with tarfile.open(self.archive,'w:gz') as archive:
            for name in photo.FILES:
                data=('verified fixture '+name).encode()
                info=tarfile.TarInfo('package/'+name);info.size=len(data)
                archive.addfile(info,io.BytesIO(data))
            # No arbitrary files/lifecycle scripts are extracted or executed.
            data=b'bad();';info=tarfile.TarInfo('package/install.js');info.size=len(data);archive.addfile(info,io.BytesIO(data))
        integrity=base64.b64encode(hashlib.sha512(self.archive.read_bytes()).digest()).decode()
        self.integrity=patch.object(photo,'INTEGRITY',integrity);self.integrity.start();self.addCleanup(self.integrity.stop)
        self.model=self.root/'model'

    def prepare(self):return photo.prepare_photo_runtime(self.model,self.archive)

    def test_archive_integrity_is_checked_before_extraction(self):
        self.archive.write_bytes(b'not the pinned archive')
        with self.assertRaisesRegex(ValueError,'SHA-512'):self.prepare()
        self.assertFalse(self.model.exists())

    def test_allowlist_and_cached_validation(self):
        self.prepare()
        self.assertEqual(set(p.name for p in self.model.iterdir()),set(photo.FILES)|{photo.MANIFEST})
        with patch.object(photo,'urlopen',side_effect=AssertionError('No network for verified cache')):
            self.assertTrue(photo.prepare_photo_runtime(self.model)['cached'])

    def test_changed_asset_and_version_are_rejected(self):
        self.prepare();(self.model/photo.FILES[0]).write_text('modified')
        with self.assertRaisesRegex(ValueError,'повреждена'):photo.photo_runtime_assets(self.model)
        self.prepare();p=self.model/photo.MANIFEST;data=json.loads(p.read_text());data['version']='another';p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'Версия'):photo.photo_runtime_assets(self.model)

    def test_symlink_and_repository_destinations_are_rejected(self):
        self.model.mkdir();(self.model/photo.FILES[0]).symlink_to(self.archive)
        original=self.archive.read_bytes()
        with self.assertRaisesRegex(ValueError,'символическую'):self.prepare()
        self.assertEqual(original,self.archive.read_bytes())
        with self.assertRaises(ValueError):photo.prepare_photo_runtime(photo.ROOT,self.archive)
        with self.assertRaises(ValueError):photo.prepare_photo_runtime(photo.ROOT/'media_strazh',self.archive)

    def test_full_build_copies_verified_model_license_and_frame(self):
        self.prepare();runtime=runtime_fixture(self.root/'python-runtime');site=self.root/'site'
        with Store(self.root/'corpus.sqlite3') as store:
            collect_once(store,[SOURCES['rt']],client_factory=FakeNetwork(),now=lambda:NOW)
            for _ in range(2):build_site(store,site,runtime_dir=runtime,photo_runtime_dir=self.model)
        self.assertTrue((site/'photo-face-frame.html').is_file())
        self.assertTrue((site/'photo-face-frame.js').is_file())
        self.assertEqual((site/'vendor/face_mesh'/photo.FILES[0]).read_bytes(),(self.model/photo.FILES[0]).read_bytes())
        self.assertIn('Apache',(site/'vendor/face_mesh/LICENSE.txt').read_text())
        self.assertTrue((site/'vendor/face_mesh/NOTICE.txt').is_file())
        self.assertFalse((site/'tests/fixtures/astronaut.png').exists())
