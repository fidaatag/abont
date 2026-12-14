"""Immutable version references in SQLite, expendable previews in the room root."""
import hashlib
import shutil
import stat
import zlib
import tempfile
import zipfile
from pathlib import Path
from uuid import uuid4

from .contracts import canonical_sha, check_candidate, validate
from .recovery_manager import write_json


def digest(path):
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise ValueError("Empty or missing package/evidence")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def directory(root, relative):
    path = root / relative
    if Path(relative).is_absolute() or ".." in Path(relative).parts or path.resolve() != root.resolve() / relative:
        raise ValueError("Unsafe artifact directory")
    return path


def manifest_rows(path, execution):
    check_candidate(path, execution)
    return sorted(({"path": f["path"], "size": (path / f["path"]).stat().st_size, "sha256": f["sha256"]}
                   for f in execution["artifacts"] + execution["evidence"]), key=lambda r: r["path"])


def stage(root, room):
    temp = tempfile.TemporaryDirectory(prefix=".work-", dir=root)
    path = Path(temp.name)
    try:
        for name in ("brief.md", "opportunity.json", "status.json"):
            shutil.copyfile(root / name, path / name)
        for name in ("deliverables", "evidence"):
            (path / name).mkdir()
        if room.get("draft"):
            draft = room["draft"]
            copy_inputs(directory(root, draft["directory"]), path, draft["execution"])
        elif room.get("packages"):
            prior = directory(root, room["packages"][-1]["directory"])
            # Revisions inherit only verified deliverables. Evidence must be produced anew.
            for item in room["execution_history"][-1]["artifacts"]:
                src = prior / item["path"]
                if src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(prior):
                    if hashlib.sha256(src.read_bytes()).hexdigest() == item["sha256"]:
                        dst = path / item["path"]
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(src, dst)
        return temp
    except Exception:
        temp.cleanup()
        raise


def copy_inputs(source, target, execution):
    check_candidate(source, execution)
    for item in execution["artifacts"] + execution["evidence"]:
        dest = target / item["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / item["path"], dest)
    check_candidate(target, execution)


def snapshot(root, path, execution, prefix):
    name = f"{prefix}/v{execution['attempt']:03}-{uuid4().hex}"
    dest = directory(root, name)
    dest.mkdir(parents=True)
    for folder in ("deliverables", "evidence"):
        (dest / folder).mkdir()
    copy_inputs(path, dest, execution)
    return name, dest


def check_archive(archive, rows):
    """Verify the ABONT transport ZIP without extracting adapter-controlled paths."""
    expected = {r["path"]: r for r in rows}
    try:
        with zipfile.ZipFile(archive) as bundle:
            members = bundle.infolist()
            if len(members) != len(expected) or bundle.comment:
                raise ValueError("Unexpected package members or metadata")
            for entry in members:
                row = expected.pop(entry.filename, None)
                if (row is None or entry.orig_filename != entry.filename or entry.is_dir()
                        or entry.file_size != row["size"] or entry.flag_bits & 1
                        or entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                        or stat.S_IFMT(entry.external_attr >> 16) not in {0, stat.S_IFREG}):
                    raise ValueError("Package member differs from manifest")
                checksum = hashlib.sha256()
                total = 0
                with bundle.open(entry) as data:
                    for block in iter(lambda: data.read(1024 * 1024), b""):
                        total += len(block)
                        checksum.update(block)
                if total != row["size"] or checksum.hexdigest() != row["sha256"]:
                    raise ValueError("Package contents differ from reviewed files")
    except (zipfile.BadZipFile, NotImplementedError, EOFError, zlib.error, RuntimeError) as exc:
        raise ValueError("Invalid or unsupported ABONT ZIP") from exc


def freeze(root, path, execution, proof=None):
    validate("execution", execution)
    rows = manifest_rows(path, execution)
    if proof is not None:
        if (proof.get("manifest_sha256") != canonical_sha(rows) or
                proof.get("package_sha256") != digest(path / "package.bin")):
            raise ValueError("Kit manifest or package mismatch")
        check_archive(path / "package.bin", rows)
    name, dest = snapshot(root, path, execution, "versions")
    archive = dest / "package.bin"
    if proof is None:
        with zipfile.ZipFile(archive, "w") as out:
            for row in rows:
                out.write(dest / row["path"], row["path"])
    else:
        shutil.copyfile(path / "package.bin", archive)
    package = dict(directory=name, attempt=execution["attempt"], manifest_sha256=canonical_sha(rows),
                   package_sha256=digest(archive), proof=proof)
    if proof and package["package_sha256"] != proof["package_sha256"]:
        raise ValueError("Kit output changed during freeze")
    check_archive(archive, rows)
    write_json(dest / "manifest.json", rows)
    write_json(dest / "package.json", package)
    return package


def preview(root, package, execution, history):
    source = directory(root, package["directory"])
    check_candidate(source, execution)
    replace = False
    if history:
        try:
            check_candidate(root, history[-1])
            replace = True
        except (OSError, ValueError):
            pass
    for name in ("deliverables", "evidence"):
        target = root / name
        if target.is_symlink():
            raise ValueError("Unsafe preview path")
        if replace and target.is_dir():
            shutil.rmtree(target)
        elif target.is_dir() and not any(target.iterdir()):
            target.rmdir()
        if target.exists():
            # Preserve operator edits and unexpected files during projection.
            target.rename(root / (".previous-" + name + "-" + uuid4().hex))
        shutil.copytree(source / name, target)


def verify(root, room):
    package = room.get("package")
    if not package or package["attempt"] != room["attempt"]:
        raise ValueError("Missing frozen package for attempt")
    source = directory(root, package["directory"])
    rows = manifest_rows(source, room["execution"])
    if canonical_sha(rows) != package["manifest_sha256"] or digest(source / "package.bin") != package["package_sha256"]:
        raise ValueError("Frozen package changed")
    check_archive(source / "package.bin", rows)
    check_candidate(root, room["execution"])
    return source
