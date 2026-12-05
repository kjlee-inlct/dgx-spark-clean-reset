import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import tarfile
import io
from analyzers.ple_analyzer import parse_maps,scan
from analyzers.system_analyzer import classify
from recovery.settings_recovery import compare,allowed

class AnalyzerTests(unittest.TestCase):
    def test_maps(self):
        a=parse_maps("1000-2000 r--s 00000000 08:01 42 /tmp/a b.ple (deleted)\nPss: 3 kB\n",True)[0]
        self.assertEqual(a["device"],[8,1])
        self.assertEqual(a["path"],"/tmp/a b.ple (deleted)")
        self.assertEqual(a["metrics_kib"]["Pss"],3)
    def test_scan_partial(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"1").mkdir(); (p/"2").mkdir()
            (p/"1"/"maps").write_text("1000-2000 r--s 00000000 08:01 42 /tmp/a.ple\n")
            for number in (1,2):
                (p/str(number)/"stat").write_text(f"{number} (fixture) S "+"0 "*18+f"{number} 0\n")
            a=scan(p)
            self.assertEqual(len(a["matches"]),1)
            self.assertEqual(len(a["errors"]),1)
            self.assertFalse(a["complete"])
    def test_classify(self):
        self.assertEqual(classify("ssh.service"),"PROTECTED_CANDIDATE")
        self.assertEqual(classify("ollama.service"),"AI_CANDIDATE")
        self.assertEqual(classify("random.service"),"UNKNOWN")
    def test_paths(self):
        self.assertFalse(allowed("etc/sysctl.d/../../passwd"))
        self.assertFalse(allowed("/etc/fstab"))
        self.assertTrue(allowed("etc/fstab"))
    def test_backup_compare(self):
        with TemporaryDirectory() as d:
            p=Path(d); root=p/"root"; (root/"etc").mkdir(parents=True)
            (root/"etc/fstab").write_text("current")
            a=p/"settings.tar.gz"
            with tarfile.open(a,"w:gz") as t:
                data=b"old"; i=tarfile.TarInfo("etc/fstab"); i.size=len(data); t.addfile(i,io.BytesIO(data))
            (p/"SHA256SUMS").write_text(hashlib.sha256(a.read_bytes()).hexdigest()+"  settings.tar.gz\n")
            self.assertEqual(compare(p,root)["files"][0]["status"],"CHANGED")
            self.assertEqual((root/"etc/fstab").read_text(),"current")
            (p/"SHA256SUMS").write_text("0"*64+"  settings.tar.gz\n")
            with self.assertRaises(ValueError): compare(p,root)

if __name__=="__main__": unittest.main()
