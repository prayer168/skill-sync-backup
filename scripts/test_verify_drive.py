import copy, json, tempfile, unittest
from pathlib import Path
from verify_drive import compare, digest

class DriveCheck(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p=Path(temp.name)
        (self.p/"x").mkdir()
        z=self.p/"x/a.zip"
        z.write_bytes(b"sample")
        (self.p/"manifest.json").write_text(json.dumps({"archives":{"x/a.zip":digest(z)}}))
        self.inv=dict(schema=1,source="Google Drive",root="abc",name=self.p.name,
          url="https://drive.google.com/drive/folders/abc",checked="2026-12-14T04:00:00Z",
          dirs=[dict(path="x",id="dir",parent="abc")],complete=True,files=[])
        for name,parent in [("x/a.zip","dir"),("manifest.json","abc")]:
            f=self.p/name
            self.inv["files"].append(dict(id=f.name,path=name,title=f.name,parent=parent,
                size=str(f.stat().st_size),sha256=digest(f)))
    def test_good(self):
        self.assertTrue(compare(self.p,self.inv)["verified"])
    def test_mismatch(self):
        for changes in [dict(size="7"),dict(sha256="a"*64),dict(sha256=None),dict(parent="abc"),dict(path="y/a.zip")]:
            with self.subTest(changes=changes):
                inv=copy.deepcopy(self.inv)
                inv["files"][0].update(changes)
                self.assertFalse(compare(self.p,inv)["verified"])
    def test_missing_duplicate(self):
        for n in (0,2):
            inv=copy.deepcopy(self.inv)
            inv["files"]=inv["files"]*n
            self.assertFalse(compare(self.p,inv)["verified"])
    def test_incomplete(self):
        self.inv["complete"]=False
        with self.assertRaises(ValueError):compare(self.p,self.inv)
    def test_local_changed(self):
        (self.p/"x/a.zip").write_bytes(b"change")
        self.assertFalse(compare(self.p,self.inv)["verified"])
if __name__=="__main__":unittest.main()
