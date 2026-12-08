#!/usr/bin/env python3
"""Index exact ISO package versions against authenticated Ubuntu snapshots.
No package installation, source execution, or modifications to the host APT.
"""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
import re
import subprocess
import tempfile
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT/"upstream/ubuntu.lock.json").read_text())
DATE = "20261016T000000Z"
BASE = "https://snapshot.ubuntu.com/ubuntu/" + DATE + "/"
KEY = "/usr/share/keyrings/ubuntu-archive-keyring.gpg"
COMPONENTS = ("main","restricted","universe","multiverse")
SUITES = ("stonking","stonking-updates","stonking-security")

def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)

def download(url, dest, cap):
    run("curl","--fail","--silent","--show-error","--proto","=https",
        "--location","--proto-redir","=https","--max-redirs","5",
        "--connect-timeout","30","--max-time","900","--max-filesize",str(cap),
        "--retry","2","--output",str(dest),url)
    if dest.stat().st_size>cap: raise ValueError("download too large")

def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def paragraphs(lines):
    record={};field=None
    for line in lines:
        line=line.rstrip("\r\n")
        if not line:
            if record: yield record
            record={};field=None
        elif line[0] in " \t":
            if field is None: raise ValueError("bad continuation")
            record[field]+="\n"+line.strip()
        else:
            field,sep,val=line.partition(":")
            if not sep or field in record: raise ValueError("invalid control field")
            record[field]=val.strip()
    if record: yield record

def checksums(value):
    out={}
    for line in value.splitlines():
        if not line: continue
        h,size,name=line.split()
        if not re.fullmatch("[0-9a-f]{64}",h) or not size.isdigit() or name in out:
            raise ValueError("invalid SHA256 table")
        out[name]=(h,int(size))
    return out

def source_ref(p):
    source=p.get("Source",p["Package"])
    m=re.fullmatch(r"([a-z0-9][a-z0-9+.-]*)(?: \(([^()\s]+)\))?",source)
    if not m: raise ValueError("bad Source field: "+source)
    return m[1],m[2] or p["Version"]

PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]*(?::[a-z0-9-]+)?")
VERSION = re.compile(r"(?:[0-9]+:)?[0-9][A-Za-z0-9.+~:-]*")
ARCH = re.compile(r"(?:amd64|i386|all|arm64|armhf|ppc64el|s390x|riscv64)")

def parse_manifest(text):
    rows=set();unknown=[]
    for number,line in enumerate(text.splitlines(),1):
        fields=line.split()
        if not fields: continue
        # Two-column dpkg-query manifests, and explicit architecture
        # columns. Any other format must be retained for inspection.
        if len(fields)==2 and PACKAGE.fullmatch(fields[0]) and VERSION.fullmatch(fields[1]):
            rows.add(tuple(fields));continue
        if len(fields)==3 and PACKAGE.fullmatch(fields[0]) and ":" not in fields[0]:
            if VERSION.fullmatch(fields[1]) and ARCH.fullmatch(fields[2]):
                rows.add((fields[0]+":"+fields[2],fields[1]));continue
            if ARCH.fullmatch(fields[1]) and VERSION.fullmatch(fields[2]):
                rows.add((fields[0]+":"+fields[1],fields[2]));continue
        unknown.append({"line":number,"text":line,"reason":"unrecognized manifest record"})
    return rows,unknown

def manifest_rows(text):
    rows,unknown=parse_manifest(text)
    if unknown: raise ValueError("unrecognized manifest record: "+repr(unknown[0]))
    yield from sorted(rows)

def iso_inventory(iso, work):
    if digest(iso)!=LOCK["sha256"]: raise ValueError("ISO is not locked upstream")
    listing=run("xorriso","-indev",str(iso),"-find","/casper","-name","*.manifest","-exec","echo","--",
                capture_output=True,text=True).stdout
    paths=[]
    for line in listing.splitlines():
        path=line.strip().strip("'")
        if re.fullmatch(r"/casper/[A-Za-z0-9._-]+\.manifest",path) and not path.endswith((".remove.manifest",".manifest-remove")):
            paths.append(path)
    if not paths: raise ValueError("No ISO-embedded package manifests found")
    packages=set();inventory=[];unparsed=[]
    for i,path in enumerate(sorted(set(paths))):
        local=work/f"manifest-{i}"
        run("xorriso","-osirrox","on","-indev",str(iso),"-extract",path,str(local))
        rows,unknown=parse_manifest(local.read_text())
        packages.update(rows)
        unparsed.extend({"path":path,**row} for row in unknown)
        inventory.append({"path":path,"sha256":digest(local),"packages":len(rows),"unrecognized":len(unknown)})
        print(f"{path}: {len(rows)} versioned package records; {len(unknown)} unrecognized",flush=True)
        if unknown: print("First unrecognized record: "+repr(unknown[0]),flush=True)
    return packages,inventory,unparsed

def indexes(work, binaries):
    binary=defaultdict(set);sources={};conflicts=set();evidence=[]
    wanted={(p.split(":")[0],v) for p,v in binaries}
    for suite in SUITES:
        release=work/"InRelease"
        plain=work/"Release"
        plain.unlink(missing_ok=True)
        download(BASE+"dists/"+suite+"/InRelease",release,4*1024**2)
        run("gpgv","--keyring",KEY,"--output",str(plain),str(release))
        fields=list(paragraphs(plain.read_text().splitlines()))
        if len(fields)!=1 or fields[0].get("Suite")!=suite: raise ValueError("wrong archive suite")
        hashes=checksums(fields[0]["SHA256"])
        for component in COMPONENTS:
            for kind in ("binary-amd64/Packages","source/Sources"):
                path=component+"/"+kind+".xz"
                if path not in hashes: raise ValueError("signed index missing: "+path)
                h,size=hashes[path];local=work/"index.xz"
                download(BASE+"dists/"+suite+"/"+path,local,size)
                if local.stat().st_size!=size or digest(local)!=h: raise ValueError("index integrity mismatch")
                evidence.append({"suite":suite,"path":path,"sha256":h,"size":size})
                with lzma.open(local,"rt",encoding="utf-8") as stream:
                    for p in paragraphs(stream):
                        if kind.startswith("binary"):
                            if (p["Package"],p["Version"]) in wanted:
                                binary[(p["Package"],p["Version"],p["Architecture"])].add(source_ref(p))
                        else:
                            key=(p["Package"],p["Version"])
                            files=checksums(p["Checksums-Sha256"])
                            record={"package":key[0],"version":key[1],"directory":p["Directory"],
                                    "files":[{"name":n,"sha256":x[0],"size":x[1]} for n,x in sorted(files.items())]}
                            if key in sources and sources[key]!=record: conflicts.add(key)
                            else: sources[key]=record
    for key in conflicts: sources.pop(key,None)
    return binary,sources,evidence

def resolve(packages,binary,sources):
    resolved=[];missing=[];chosen={}
    for package,version in sorted(packages):
        name,_,arch=package.partition(":")
        refs=set()
        for a in ([arch,"all"] if arch else ["amd64","all"]):
            refs.update(binary.get((name,version,a),()))
        if len(refs)!=1:
            missing.append({"binary":package,"version":version,"reason":"missing or ambiguous binary version"});continue
        key=next(iter(refs))
        if key not in sources:
            missing.append({"binary":package,"version":version,"reason":"missing or conflicting source record","source":list(key)});continue
        chosen[key]=sources[key]
        resolved.append({"binary":package,"version":version,"source":key[0],"source_version":key[1]})
    return resolved,missing,[chosen[k] for k in sorted(chosen)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iso",type=Path,default=ROOT/"downloads"/LOCK["iso"])
    p.add_argument("--output",type=Path,default=ROOT/"output"/"source-lock.json")
    p.add_argument("--inventory-output",type=Path,default=ROOT/"output"/"iso-inventory.json")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        packages,inventory,unparsed=iso_inventory(a.iso,Path(tmp))
        a.inventory_output.parent.mkdir(parents=True,exist_ok=True)
        a.inventory_output.write_text(json.dumps({"iso_sha256":LOCK["sha256"],"manifests":inventory,
            "packages":sorted(packages),"unparsed":unparsed},indent=2)+"\n")
        print(f"Inventory: {len(packages)} distinct package/version entries; {len(unparsed)} unrecognized records",flush=True)
        binary,sources,evidence=indexes(Path(tmp),packages)
        resolved,missing,chosen=resolve(packages,binary,sources)
    report={"iso_sha256":LOCK["sha256"],"snapshot":DATE,"archive":BASE,
            "manifest_inventory":inventory,"index_evidence":evidence,"binary_count":len(packages),
            "resolved":resolved,"unresolved":missing,"sources":chosen,
            "unparsed_manifest_records":unparsed,
            "complete_deb_manifest_resolution":not missing and not unparsed,
            "scope":"ISO embedded DEB manifests only; separate snap, firmware and non-DEB audit required"}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(f"Resolved {len(resolved)}/{len(packages)} binary/version entries to {len(chosen)} source packages; {len(missing)} unresolved")

if __name__=="__main__": main()
