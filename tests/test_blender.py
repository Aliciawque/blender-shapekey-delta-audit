import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BLENDER=shutil.which(os.environ.get("BLENDER","blender"))
MARK="BLENDER_SHAPEKEY_DELTA_AUDIT "

@unittest.skipUnless(BLENDER,"requires Blender")
class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        cls.blend=Path(d.name)/"fixture.blend"
        p=subprocess.run([BLENDER,"-b","--factory-startup","--disable-autoexec","--python-exit-code","3",
                          "--python",str(ROOT/"tests/make_fixture.py"),"--",str(cls.blend)],
                         capture_output=True,text=True,timeout=60)
        if p.returncode or not cls.blend.is_file():
            raise RuntimeError(p.stdout+p.stderr)
        cls.digest=hashlib.sha256(cls.blend.read_bytes()).hexdigest()

    def audit(self,key,parent="JawBase",*opts):
        p=subprocess.run([BLENDER,"-b","--factory-startup","--disable-autoexec",str(self.blend),
                          "--python-exit-code","3","--python",str(ROOT/"blender_shapekey_delta_audit.py"),
                          "--","--object","Face","--key",key,"--relative-to",parent,"--allow-group","Mouth",*opts],
                         capture_output=True,text=True,timeout=60)
        self.assertEqual(hashlib.sha256(self.blend.read_bytes()).hexdigest(),self.digest)
        lines=[l[len(MARK):] for l in p.stdout.splitlines() if l.startswith(MARK)]
        if p.returncode in (0,1):
            self.assertEqual(len(lines),1,p.stdout+p.stderr)
        return p.returncode,json.loads(lines[0]) if lines else None

    def test_raw_delta_uses_actual_relative_key_not_basis(self):
        rc,r=self.audit("MouthOpen")
        self.assertEqual((rc,r["changed_inside"],r["changed_outside"],r["max_delta"]),(0,1,0,.25))

    def test_mask_and_mute_do_not_hide_export_preflight_leak(self):
        rc,r=self.audit("MaskedLeak")
        self.assertEqual((rc,r["outside_indices_first_100"],r["runtime_key_mask"],r["runtime_key_muted"],r["allow_group_vertex_count"]),(1,[2],"Mouth",True,2))

    def test_wrong_approved_parent_does_not_fake_geometry(self):
        rc,r=self.audit("MouthOpen","Basis")
        self.assertEqual((rc,r["relative_key_matches"],r["changed_outside"],r["actual_relative_key"]),(1,False,0,"JawBase"))

    def test_required_movement(self):
        self.assertEqual(self.audit("NoDelta")[0],1)
        self.assertEqual(self.audit("MouthOpen","JawBase","--min-changed","2")[0],1)

    def test_tiny_delta_and_bad_argument(self):
        self.assertEqual(self.audit("TinyLeak")[0],1)
        self.assertEqual(self.audit("TinyLeak","JawBase","--epsilon",".00002")[0],0)
        self.assertEqual(self.audit("Basis")[0],2)
