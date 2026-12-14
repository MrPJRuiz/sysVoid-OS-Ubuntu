import importlib.util
import json
import hashlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"scripts"/(name+".py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

index=load("index-sources")
mirror=load("mirror-sources")
archive=load("checkpoint")

class CheckpointTests(unittest.TestCase):
    def test_verified_and_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            (src / "pool").mkdir(parents=True)
            (src / "pool/file").write_bytes(b"abc")
            archive.checkpoint(src, dst)
            self.assertTrue((dst / "COMPLETE").exists())
            self.assertEqual((dst / "SHA256SUMS").read_text(),
                             hashlib.sha256(b"abc").hexdigest() + "  files/pool/file\n")
            with self.assertRaises(FileExistsError):
                archive.checkpoint(src, dst)
            with self.assertRaises(ValueError):
                archive.checkpoint(src, src / "nested")

    def test_incomplete_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            src.mkdir()
            (src / "file").write_bytes(b"abc")
            with patch.object(archive.shutil, "copyfileobj"), self.assertRaises(OSError):
                archive.checkpoint(src, dst)
            self.assertFalse((dst / "COMPLETE").exists())

class SourceTests(unittest.TestCase):
    def test_rejected_source_cannot_be_restored_by_another_component(self):
        import lzma
        binary = b"Package: foo\nVersion: 1\nArchitecture: all\n"
        source = ("Package: foo\nVersion: 1\nDirectory: pool/main/f/foo\n"
                  "Checksums-Sha256:\n " + "a"*64 + " 1 foo.dsc\n")
        invalid = source + "Checksums-Sha512:\n " + "b"*128 + " 2 foo.dsc\n"
        files = {}
        release = "Suite: test\nSHA256:\n"
        for component, record in [("main", invalid), ("universe", source)]:
            for kind, data in [("binary-amd64/Packages", binary),
                               ("source/Sources", record.encode())]:
                name = f"{component}/{kind}.xz"
                blob = lzma.compress(data)
                files[index.BASE+"dists/test/"+name] = blob
                release += f" {hashlib.sha256(blob).hexdigest()} {len(blob)} {name}\n"
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(index, "SUITES", ["test"]), \
             patch.object(index, "COMPONENTS", ["main", "universe"]), \
             patch.object(index, "download", lambda url, dest, cap: dest.write_bytes(files.get(url,b""))), \
             patch.object(index, "run", lambda *args: (Path(tmp)/"Release").write_text(release)):
            wanted = {("foo", "1")}
            binaries, sources, evidence = index.indexes(Path(tmp), wanted)
            self.assertEqual(evidence[1]["rejected_sources"][0]["package"], "foo")
            self.assertFalse(sources)
            self.assertEqual(len(index.resolve(wanted, binaries, sources)[1]), 1)

    def test_exact_versions(self):
        packages={("libfoo","1.2-1+b1"),("libfoo","1.1-1"),("missing","3")}
        binary={("libfoo","1.2-1+b1","amd64"):{("foo","1.2-1")},
                ("libfoo","1.1-1","amd64"):{("foo","1.1-1")}}
        sources={("foo","1.2-1"):{"package":"foo","version":"1.2-1"},
                 ("foo","1.1-1"):{"package":"foo","version":"1.1-1"}}
        resolved,missing,chosen=index.resolve(packages,binary,sources)
        self.assertEqual(len(resolved),2);self.assertEqual(len(chosen),2)
        self.assertEqual(missing[0]["binary"],"missing")

    def test_control(self):
        records=list(index.paragraphs(["Package: foo","Source: bar (1:2-3)","Version: 1:2-3+b1",""]))
        self.assertEqual(index.source_ref(records[0]),("bar","1:2-3"))
        self.assertEqual(list(index.manifest_rows("foo:amd64 1:2-3\n")),[("foo:amd64","1:2-3")])

    def test_manifest_variants(self):
        rows,unknown=index.parse_manifest("foo 1.2 amd64\nbar all 2.3\nbaz 3.0\nmissing-version\n")
        self.assertEqual(rows,{("foo:amd64","1.2"),("bar:all","2.3"),("baz","3.0")})
        self.assertEqual(unknown,[{"line":4,"text":"missing-version","reason":"unrecognized manifest record"}])
        with self.assertRaises(ValueError):list(index.manifest_rows("missing-version"))

    def test_layered_manifests(self):
        raw={
            "minimal.manifest.full":"--- /tmp/.manifest.full\tdate\n+++ /tmp/minimal.manifest.full\tdate\n@@ -0,0 +1,2 @@\n+foo 1\n+bar 2\n",
            "minimal.en.manifest.full":"--- /tmp/minimal.manifest.full\tdate\n+++ /tmp/minimal.en.manifest.full\tdate\n@@ -1,2 +1,3 @@\n foo 1\n-bar 2\n+bar 3\n+baz 4\n",
            "minimal.en.extra.manifest.full":""
        }
        result=index.reconstruct(raw)
        self.assertEqual(result["minimal.manifest.full"],["foo 1","bar 2"])
        self.assertEqual(result["minimal.en.manifest.full"],["foo 1","bar 3","baz 4"])
        self.assertEqual(result["minimal.en.extra.manifest.full"],result["minimal.en.manifest.full"])
        raw["minimal.en.manifest.full"]=raw["minimal.en.manifest.full"].replace("-bar 2","-bar 9")
        with self.assertRaises(ValueError):index.reconstruct(raw)

    def test_real_casper_set_delta_and_snap(self):
        raw={
            "minimal.manifest.full":"--- /tmp/.manifest.full\tdate\n+++ /tmp/minimal.manifest.full\tdate\n+foo\t1\n+snap:bare\tstable\t5\n",
            "minimal.en.manifest.full":"--- /tmp/minimal.manifest.full\tdate\n+++ /tmp/minimal.en.manifest.full\tdate\n-foo\t1\n+foo\t2\n"
        }
        layers=index.reconstruct(raw)
        deb,snaps=index.separate_snaps(layers["minimal.en.manifest.full"])
        self.assertEqual(index.parse_manifest("\n".join(deb)),({("foo","2")},[]))
        self.assertEqual(snaps,{("bare","stable","5")})
        raw["minimal.en.manifest.full"]=raw["minimal.en.manifest.full"].replace("-foo\t1","-foo\t9")
        with self.assertRaises(ValueError):index.reconstruct(raw)

    def test_strong_hash_tables(self):
        self.assertEqual(index.checksums("a"*128+" 5 main/source/Sources.xz","sha512"),
                         {"main/source/Sources.xz":("a"*128,5)})
        with self.assertRaises(ValueError):index.checksums("a"*32+" 5 a")

    def test_sha512_source_objects(self):
        payload=b"source archive"
        strong=hashlib.sha512(payload).hexdigest()
        short=hashlib.sha256(payload).hexdigest()
        line=f"{strong} {len(payload)} foo_1.dsc"
        record={"Checksums-Sha512":line}
        objects=index.source_objects(record)
        self.assertEqual(objects,[{"name":"foo_1.dsc","size":len(payload),"digests":{"sha512":strong}}])
        record["Checksums-Sha256"]=f"{short} {len(payload)} foo_1.dsc"
        objects=index.source_objects(record)
        lock={"archive":index.BASE,"complete_deb_manifest_resolution":True,
              "sources":[{"package":"foo","version":"1","directory":"pool/main/f/foo","files":objects}]}
        _,plan,total=mirror.plan(lock,set(),100)
        self.assertEqual(total,len(payload))
        hashes,size=next(iter(plan.values()))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample";p.write_bytes(payload)
            self.assertTrue(mirror.verify(p,hashes,size))
            p.write_bytes(b"x"*len(payload))
            self.assertFalse(mirror.verify(p,hashes,size))
        record["Checksums-Sha256"]=f"{short} 99 foo_1.dsc"
        with self.assertRaises(ValueError):index.source_objects(record)
        with self.assertRaises(ValueError):index.source_objects({"Checksums-Sha1":"a"*40+" 1 foo"})

    def test_parallel_resume(self):
        payload = b"sample"
        hashes = {"sha256": hashlib.sha256(payload).hexdigest()}
        objects = {f"pool/main/a/abc/{n}.dsc": (hashes, len(payload)) for n in range(4)}
        def download(command, **kwargs):
            Path(command[command.index("--output")+1]).write_bytes(payload)
        with tempfile.TemporaryDirectory() as tmp, patch.object(mirror.subprocess, "run", download):
            root = Path(tmp)
            report = mirror.fetch(index.BASE, objects, root, 2)
            self.assertEqual(report, {"verified_objects": 4, "bytes": 24})
            with patch.object(mirror.subprocess, "run", side_effect=AssertionError):
                mirror.fetch(index.BASE, objects, root, 2)
                (root / next(iter(objects))).write_bytes(b"broken")
                with self.assertRaises(ValueError):
                    mirror.fetch(index.BASE, objects, root, 2)

    def test_mirror_guard(self):
        record={"package":"foo","version":"1","directory":"pool/main/f/foo",
                "files":[{"name":"foo_1.dsc","sha256":"a"*64,"size":10}]}
        lock={"archive":index.BASE,"complete_deb_manifest_resolution":False,"sources":[record]}
        with self.assertRaises(ValueError):mirror.plan(lock,set(),100)
        self.assertEqual(mirror.plan(lock,{"foo"},100)[2],10)
        with self.assertRaises(ValueError):mirror.plan(lock,{"foo"},9)
        with self.assertRaises(ValueError):mirror.plan(lock,{"bar"},100)
        record["directory"]="pool/main/f/.."
        with self.assertRaises(ValueError):mirror.plan(lock,{"foo"},100)

if __name__=="__main__":unittest.main()
