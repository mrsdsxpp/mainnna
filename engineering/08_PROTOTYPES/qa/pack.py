"""Reproduce the *engineering* ZIP from a clean extracted tree. Does not build KINETRA."""
import argparse, hashlib, io, os, sys, zipfile
from pathlib import Path
from verify_release import inspect
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--out",type=Path,required=True,help="new ZIP path outside extracted root");cli.add_argument("--save-manifest",action="store_true",help="write generated manifest also to the engineering source root");a=cli.parse_args()
    root=Path(__file__).resolve().parents[2]; dest=a.out.resolve()
    if dest.exists() or dest==root or root in dest.parents: raise SystemExit("use a new path outside the source root")
    top={"00_EXECUTIVE_SUMMARY.md","10_CONSOLIDATED_SPECIFICATION.md","11_IMPLEMENTATION_PLAN.md","12_MASTER_ACCEPTANCE_CRITERIA.md","13_UNRESOLVED_QUESTIONS.md","14_AGENT_CONTRIBUTIONS.md","15_MASTER_PROMPT_CLAUDE.md"}
    dirs={"01_ARCHITECTURE","02_INTELLIGENCE","03_VIDEO_PRODUCTION","04_MOTION_ENGINE","05_AUTOMATION","06_DESIGN","07_QA","08_PROTOTYPES","09_ADDITIONAL_RESEARCH"}
    blobs={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise SystemExit("cannot package symlinks: "+p.name)
        if p.is_dir():continue
        rel=p.relative_to(root)
        if rel.as_posix()=="16_MANIFEST.md":continue
        if rel.parts[0] not in dirs and rel.as_posix() not in top:raise SystemExit("unexpected member: "+rel.as_posix())
        if p.suffix.lower() not in {'.md','.py','.cjs','.sql','.json','.html','.txt','.mp4'} or any(x.startswith('.') for x in rel.parts):raise SystemExit("unexpected file "+rel.as_posix())
        if p.suffix=='.mp4' and rel.as_posix() not in {'08_PROTOTYPES/motion/samples/ring.mp4','08_PROTOTYPES/motion/samples/tower.mp4'}:raise SystemExit("unexpected media")
        blobs[rel.as_posix()]=p.read_bytes()
    if not top.issubset(blobs) or not all(any(k.startswith(d+'/') for k in blobs) for d in dirs):raise SystemExit("required section missing")
    header="# Манифест KINETRA_ENGINEERING.zip\n\nЭто инженерная спецификация, не KINETRA_SOURCE.zip. Файлов в архиве: "+str(len(blobs)+1)+". Источник исследования SHA-256: 3f165b3cba83a609fb045175d332c031f88e44a8cf5c8e01adb3f76aadc1243f. Схема строк: SHA-256, число байтов, относительный путь. Сам 16_MANIFEST.md исключён из списка, чтобы избежать самоссылки; его защищает внешний digest ZIP. ZIP создан с отсортированными именами, отметкой 1980-01-01 00:00:00, едиными правами и Deflate уровня 9. Упаковка байт-в-байт воспроизводится в одной версии среды; сравнивайте manifest на других версиях zlib. Проверка: python -B 08_PROTOTYPES/qa/verify_release.py <путь_к_ZIP>. Пересборка из чистой распаковки: python -B 08_PROTOTYPES/qa/pack.py --out <новый_путь_снаружи>.\n\n~~~text\n"
    manifest=(header+"".join(hashlib.sha256(b).hexdigest()+"  "+str(len(b))+"  "+n+"\n" for n,b in sorted(blobs.items()))+"~~~\n").encode()
    existing=root/'16_MANIFEST.md'
    if a.save_manifest: existing.write_bytes(manifest)
    elif not existing.exists() or existing.read_bytes()!=manifest:raise SystemExit("input manifest is missing or does not match the clean original")
    blobs["16_MANIFEST.md"]=manifest
    with zipfile.ZipFile(dest,"x") as z:
        for n,b in sorted(blobs.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    count,links=inspect(dest);print(f"PASS {count} files, {links} relative links, {dest.stat().st_size} bytes, SHA256 {hashlib.sha256(dest.read_bytes()).hexdigest()}")
if __name__=="__main__":main()
