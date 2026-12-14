#!/usr/bin/env python3
"""Materialize a verified source-package mirror from a generated source lock.
Run on a persistent Linux build host. Never execute downloaded source.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

def digest(path,algorithm="sha256"):
    with path.open("rb") as f: return hashlib.file_digest(f,algorithm).hexdigest()

def verify(path,hashes,size):
    return path.is_file() and path.stat().st_size==size and all(digest(path,a)==h for a,h in hashes.items())

def plan(lock, names, budget):
    base=lock["archive"]
    if not re.fullmatch(r"https://snapshot\.ubuntu\.com/ubuntu/[0-9]{8}T[0-9]{6}Z/",base):
        raise ValueError("Unrecognized snapshot archive")
    if not names and not lock["complete_deb_manifest_resolution"]:
        raise ValueError("Source lock has unresolved binary packages; use an explicit subset")
    selected=[p for p in lock["sources"] if not names or p["package"] in names]
    if not selected or names-set(p["package"] for p in selected): raise ValueError("Requested source missing")
    objects={}
    for p in selected:
        d=p["directory"]
        if not re.fullmatch(r"pool/(main|universe|restricted|multiverse)/[a-z0-9+.-]+/[a-z0-9+.-]+",d) or ".." in d:
            raise ValueError("Unexpected pool path")
        for f in p["files"]:
            n=f["name"];size=f["size"]
            hashes=f.get("digests",{"sha256":f.get("sha256")})
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+~_-]+",n) or ".." in n or type(size) is not int or size<=0 or not isinstance(hashes,dict) or not hashes:
                raise ValueError("Invalid source object")
            for a,h in hashes.items():
                if a not in ("sha256","sha512") or not isinstance(h,str) or not re.fullmatch("[0-9a-f]{"+str(hashlib.new(a).digest_size*2)+"}",h):
                    raise ValueError("Unsupported or invalid source digest")
            key=d+"/"+n
            if key in objects and objects[key]!=(hashes,size): raise ValueError("Conflicting source object")
            objects[key]=(hashes,size)
    total=sum(s for h,s in objects.values())
    if total>budget: raise ValueError(f"Mirror needs {total} bytes; budget is {budget}")
    return base,objects,total

def fetch(base,objects,out,jobs=1):
    def transfer(name):
        hashes,size=objects[name]
        dest=out/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.is_symlink():raise ValueError("Symlink destination")
        if not dest.resolve().is_relative_to(out.resolve()):raise ValueError("Output path escape")
        if dest.exists():
            if not verify(dest,hashes,size):
                raise ValueError("Existing source object mismatch: "+name)
            return
        with tempfile.TemporaryDirectory(prefix=".source-",dir=dest.parent) as tmp:
            part=Path(tmp)/"source"
            subprocess.run(["curl","--fail","--silent","--show-error","--proto","=https",
                 "--location","--proto-redir","=https","--max-redirs","5",
                 "--connect-timeout","30","--max-time","1800","--retry","2",
                 "--max-filesize",str(size),"--output",str(part),base+name],check=True)
            if not verify(part,hashes,size):raise ValueError("Source checksum mismatch: "+name)
            os.link(part,dest)
    with ThreadPoolExecutor(max_workers=jobs) as workers:
        for _ in workers.map(transfer,sorted(objects)):
            pass
    return {"verified_objects":len(objects),"bytes":sum(s for h,s in objects.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lock",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--package",action="append",default=[])
    p.add_argument("--max-bytes",type=int,required=True)
    p.add_argument("--apply",action="store_true")
    p.add_argument("--jobs",type=int,choices=range(1,9),default=1)
    a=p.parse_args()
    lock=json.loads(a.lock.read_text())
    base,objects,total=plan(lock,set(a.package),a.max_bytes)
    print(json.dumps({"objects":len(objects),"bytes":total,"apply":a.apply},indent=2))
    if a.apply:
        a.output.mkdir(parents=True,exist_ok=True)
        report=fetch(base,objects,a.output,a.jobs)
        report.update({"snapshot":lock["snapshot"],"lock_sha256":digest(a.lock),"selected_packages":a.package,
                       "scope":"explicit subset" if a.package else "resolved ISO DEB manifest sources"})
        (a.output/"mirror-verification.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2))

if __name__=="__main__":main()
