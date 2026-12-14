#!/usr/bin/env python3
"""Index exact ISO package versions against authenticated Ubuntu snapshots.
No package installation, source execution, or modifications to the host APT.
"""
import argparse
import hashlib
import gzip
import json
import lzma
from pathlib import Path
import re
import subprocess
import tempfile
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT/"upstream/ubuntu.lock.json").read_text())
DATE = "20261013T120000Z"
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

def digest(p, algorithm="sha256"):
    with p.open("rb") as f: return hashlib.file_digest(f,algorithm).hexdigest()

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

def checksums(value, algorithm="sha256"):
    out={}
    for line in value.splitlines():
        if not line: continue
        h,size,name=line.split()
        if not re.fullmatch("[0-9a-f]{"+str(hashlib.new(algorithm).digest_size*2)+"}",h) or not size.isdigit() or name in out:
            raise ValueError("invalid "+algorithm+" table")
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

HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?")

def full_name(line,prefix):
    if not line.startswith(prefix): raise ValueError("missing diff header")
    name=line[len(prefix):].split("\t",1)[0].rsplit("/",1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9._-]*\.manifest\.full",name):
        raise ValueError("unexpected manifest diff path")
    return name

def apply_delta(parent, lines):
    """Apply unified diff exactly; no fuzz, shell patch or filesystem writes."""
    result=[];cursor=0;i=2
    while i<len(lines):
        match=HUNK.fullmatch(lines[i])
        if not match: raise ValueError("invalid diff hunk header")
        old_start,old_count,new_start,new_count=(int(match[1]),int(match[2] or 1),int(match[3]),int(match[4] or 1))
        old_at=old_start-(old_count!=0);new_at=new_start-(new_count!=0)
        if not cursor<=old_at<=len(parent): raise ValueError("old hunk range")
        result.extend(parent[cursor:old_at]);cursor=old_at
        if len(result)!=new_at: raise ValueError("new hunk range")
        i+=1;old_seen=new_seen=0
        while i<len(lines) and not lines[i].startswith("@@ "):
            row=lines[i];i+=1
            if not row or row[0] not in " +-": raise ValueError("invalid diff line")
            mark,data=row[0],row[1:]
            if mark in " -":
                if cursor>=len(parent) or parent[cursor]!=data: raise ValueError("parent manifest mismatch")
                cursor+=1;old_seen+=1
            if mark in " +": result.append(data);new_seen+=1
        if (old_seen,new_seen)!=(old_count,new_count): raise ValueError("diff hunk count mismatch")
    result.extend(parent[cursor:])
    return result

def apply_set_delta(parent,lines):
    # Casper uses a header-only diff with explicit added/removed records,
    # not necessarily a positional unified diff. Compare full record text.
    current=set(parent)
    if len(current)!=len(parent):raise ValueError("duplicate parent record")
    removed=set();added=set()
    for row in lines[2:]:
        if not row or row[0] not in "+-" or not row[1:].strip():raise ValueError("invalid set delta")
        bucket=added if row[0]=="+" else removed
        if row[1:] in bucket:raise ValueError("duplicate delta record")
        bucket.add(row[1:])
    if not removed<=current or added&(current-removed):raise ValueError("set delta does not match parent")
    return sorted((current-removed)|added)

def separate_snaps(lines):
    deb=[];snaps=set()
    for line in lines:
        m=re.fullmatch(r"snap:([a-z0-9][a-z0-9-]*)\s+([A-Za-z0-9/._-]+)\s+([0-9]+)",line)
        if m:snaps.add(m.groups())
        else:deb.append(line)
    return deb,snaps

def reconstruct(manifests):
    """Materialize every installation layer from its named parent."""
    finished={".manifest.full":[]};active=set()
    def visit(name):
        if name in finished: return finished[name]
        if name in active or name not in manifests: raise ValueError("missing or cyclic parent: "+name)
        active.add(name)
        rows=manifests[name].splitlines()
        if rows and rows[0].startswith("--- "):
            if len(rows)<3 or full_name(rows[1],"+++ ")!=name: raise ValueError("diff target mismatch")
            parent=visit(full_name(rows[0],"--- "))
            result=apply_delta(parent,rows) if rows[2].startswith("@@ ") else apply_set_delta(parent,rows)
        elif not rows:
            # An empty diff represents an unchanged immediate parent layer.
            stem=name.removesuffix(".manifest.full")
            parent=stem.rpartition(".")[0]+".manifest.full"
            result=list(visit(parent))
        else: result=rows
        active.remove(name);finished[name]=result
        return result
    for name in sorted(manifests): visit(name)
    return {name:finished[name] for name in manifests}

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
    packages=set();inventory=[];unparsed=[];raw={};metadata={};snaps=set()
    for i,path in enumerate(sorted(set(paths))):
        local=work/f"manifest-{i}"
        run("xorriso","-osirrox","on","-indev",str(iso),"-extract",path,str(local))
        name=Path(path).name+".full"
        raw[name]=local.read_text()
        metadata[name]={"path":path,"sha256":digest(local)}
    for name,lines in reconstruct(raw).items():
        deb,layer_snaps=separate_snaps(lines)
        snaps.update(layer_snaps)
        rows,unknown=parse_manifest("\n".join(deb))
        path=metadata[name]["path"]
        packages.update(rows)
        unparsed.extend({"path":path,**row} for row in unknown)
        inventory.append({**metadata[name],"packages":len(rows),"unrecognized":len(unknown),"snap_records":len(layer_snaps),
                          "reconstructed_sha256":hashlib.sha256(("\n".join(lines)+"\n").encode()).hexdigest()})
        print(f"{path}: {len(rows)} reconstructed package records; {len(unknown)} unrecognized",flush=True)
    if not packages: raise ValueError("No versioned package records reconstructed")
    return packages,inventory,unparsed,sorted(snaps)

def source_objects(record):
    fields={k.lower():v for k,v in record.items()}
    algorithms=[a for a in ("sha512","sha256") if "checksums-"+a in fields]
    if not algorithms:
        raise ValueError("No supported strong source checksum: "+record.get("Package","?")+" fields="+str(sorted(record)))
    tables={a:checksums(fields["checksums-"+a],a) for a in algorithms}
    strongest=tables[algorithms[0]]
    if not strongest: raise ValueError("Empty source checksum table")
    for table in tables.values():
        if {n:s for n,(_,s) in table.items()}!={n:s for n,(_,s) in strongest.items()}:
            raise ValueError("Source checksum tables disagree")
    return [{"name":n,"size":size,"digests":{a:tables[a][n][0] for a in algorithms}}
            for n,(_,size) in sorted(strongest.items())]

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
        algorithm=next((a for a in ("sha256","sha512") if a.upper() in fields[0]),None)
        if algorithm is None: raise ValueError("No supported strong digest in signed Release; fields="+str(sorted(fields[0])))
        hashes=checksums(fields[0][algorithm.upper()],algorithm)
        for component in COMPONENTS:
            for kind in ("binary-amd64/Packages","source/Sources"):
                path=next((component+"/"+kind+ext for ext in (".xz",".gz") if component+"/"+kind+ext in hashes),None)
                if path is None: raise ValueError("signed index missing: "+component+"/"+kind)
                h,size=hashes[path];local=work/"index.compressed"
                download(BASE+"dists/"+suite+"/"+path,local,size)
                if local.stat().st_size!=size or digest(local,algorithm)!=h: raise ValueError("index integrity mismatch")
                evidence.append({"suite":suite,"path":path,"algorithm":algorithm,"digest":h,"size":size})
                print(f"Authenticated {suite}/{path}",flush=True)
                with (lzma.open if path.endswith(".xz") else gzip.open)(local,"rt",encoding="utf-8") as stream:
                    for p in paragraphs(stream):
                        if kind.startswith("binary"):
                            if (p["Package"],p["Version"]) in wanted:
                                binary[(p["Package"],p["Version"],p["Architecture"])].add(source_ref(p))
                        else:
                            key=(p["Package"],p["Version"])
                            try:
                                files=source_objects(p)
                            except ValueError as error:
                                conflicts.add(key)
                                evidence[-1].setdefault("rejected_sources",[]).append(
                                    {"package":key[0],"version":key[1],"reason":str(error)})
                                print(f"Rejected {key}: {error}",flush=True)
                                continue
                            record={"package":key[0],"version":key[1],"directory":p["Directory"],
                                    "files":files}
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
        packages,inventory,unparsed,snaps=iso_inventory(a.iso,Path(tmp))
        a.inventory_output.parent.mkdir(parents=True,exist_ok=True)
        a.inventory_output.write_text(json.dumps({"iso_sha256":LOCK["sha256"],"manifests":inventory,
            "packages":sorted(packages),"unparsed":unparsed,"snaps":snaps},indent=2)+"\n")
        print(f"Inventory: {len(packages)} distinct package/version entries; {len(unparsed)} unrecognized records",flush=True)
        binary,sources,evidence=indexes(Path(tmp),packages)
        resolved,missing,chosen=resolve(packages,binary,sources)
    report={"iso_sha256":LOCK["sha256"],"snapshot":DATE,"archive":BASE,
            "manifest_inventory":inventory,"index_evidence":evidence,"binary_count":len(packages),
            "resolved":resolved,"unresolved":missing,"sources":chosen,
            "unparsed_manifest_records":unparsed,"snap_inventory":snaps,
            "complete_deb_manifest_resolution":not missing and not unparsed,
            "scope":"ISO embedded DEB manifests only; separate snap, firmware and non-DEB audit required"}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(f"Resolved {len(resolved)}/{len(packages)} binary/version entries to {len(chosen)} source packages; {len(missing)} unresolved")

if __name__=="__main__": main()
