#!/usr/bin/env python3
"""生成增量更新包：只打「这一版相对上一版变了」的文件。

为什么值得做（2026-12-05 实测 v0.5.4 → v0.5.5）：
- 完整安装包 186.7 MB，其中 `Cairn.exe` 未压缩 250 MB、`cairn-backend.exe` 24.5 MB；
- 但 1723 个文件里只有 16 个真的变了；
- `Cairn.exe` 只差 8 KB（PE 版本资源），`cairn-backend.exe` 在固定 SOURCE_DATE_EPOCH
  之后可以逐字节复现 —— 所以「变化的文件」压缩后只有十几 MB。

为什么用 NSIS 而不是自己在退出后替换文件：
替换 `resources/backend/cairn-backend.exe` 必须先让进程退出，再靠一个外部脚本搬运，
搬一半失败就是「应用打不开」。NSIS 本身就是干这个的，覆盖失败会报错而不是留半套文件；
而且它和现有「下载安装包 → 打开安装程序」的流程完全一致，客户端只多一个 `/D=`。

用法（在打完整包之后）：

    python tools/make_patch.py \\
        --old desktop/release-v0.5.5/win-unpacked \\
        --new desktop/release-v0.5.6/win-unpacked \\
        --from 0.5.5 --to 0.5.6 \\
        --out desktop/release-v0.5.6/Cairn-0.5.6-from-0.5.5-patch.exe

产物名会被客户端按 `-from-<旧版本>-patch.exe` 认出来（见 `desktop/updater.js`）。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

# 这两个文件之一变了就说明 Electron 壳/后端真改了，不能只靠文件级比较决定要不要带上。
# `Cairn.exe` 每次打包都会被 rcedit 重写 PE 资源（版本号），字节永远不同 —— 但功能性
# 差异只有那几 KB。所以单独按「差异块占比」判断，而不是直接比 sha256。
SHELL_EXE = "Cairn.exe"
DIFF_RATIO_LIMIT = 0.02   # 差异超过 2% 才认为 Cairn.exe 真的换了一版


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root: Path) -> dict[str, tuple[int, str]]:
    out: dict[str, tuple[int, str]] = {}
    for p in root.rglob("*"):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = (p.stat().st_size, sha256(p))
    return out


def differs_meaningfully(old: Path, new: Path, block: int = 4096) -> bool:
    """Cairn.exe 是否真换了一版。

    按 4 KB 分块比：只有 PE 资源被改写时，差异块占比极低（实测 2/60995）。
    换 Electron 大版本或重打包时，差异会铺满整个文件。
    """
    if old.stat().st_size != new.stat().st_size:
        return True
    old_blocks = set()
    with old.open("rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            old_blocks.add(hashlib.sha1(b).digest())
    total = 0
    diff = 0
    with new.open("rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            total += 1
            if hashlib.sha1(b).digest() not in old_blocks:
                diff += 1
    ratio = diff / total if total else 1.0
    print(f"  {SHELL_EXE}: {diff}/{total} 块不同（{ratio:.2%}）", flush=True)
    return ratio > DIFF_RATIO_LIMIT


def find_makensis() -> Path | None:
    """electron-builder 把 NSIS 放在 Cache 里；没打过包就找不到。"""
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "electron-builder" / "Cache"
    hits = sorted(base.glob("nsis-*/**/makensis.exe"))
    return hits[-1] if hits else None


def nsi_escape(text: str) -> str:
    # NSIS 把 $ 当变量前缀；路径里出现要写成 $$。文件名一般没有，但别赌
    return text.replace("$", "$$").replace('"', '$\\"')


def build_nsi(script: Path, out: Path, files: list[str], deleted: list[str],
              app_dir: Path, from_ver: str, to_ver: str) -> None:
    # 按目录分组：SetOutPath 一次写一批，比每个文件都切一次目录清楚
    groups: dict[str, list[str]] = {}
    for rel in files:
        parent = str(Path(rel).parent).replace("/", "\\")
        groups.setdefault("" if parent == "." else parent, []).append(rel)

    lines = [
        "; 由 tools/make_patch.py 生成，勿手改",
        "Unicode true",
        '!include "MUI2.nsh"',
        "",
        f'!define TO_VER "{to_ver}"',
        f'!define FROM_VER "{from_ver}"',
        'Name "Cairn"',
        f'OutFile "{nsi_escape(str(out))}"',
        'InstallDir "$LOCALAPPDATA\\Programs\\Cairn"',
        "RequestExecutionLevel user",
        "SetCompressor /SOLID lzma",
        "XPStyle on",
        "",
        # 没有欢迎页：更新包只写十来个文件，多一次「下一步」纯属折腾。
        # 装完停在完成页，勾着「运行 Cairn」—— 用户点一下就回到应用。
        'Caption "Cairn ${TO_VER} 更新"',
        'BrandingText "Cairn ${FROM_VER} → ${TO_VER}：只写入变化的文件"',
        "!insertmacro MUI_PAGE_INSTFILES",
        '!define MUI_FINISHPAGE_RUN "$INSTDIR\\Cairn.exe"',
        '!define MUI_FINISHPAGE_RUN_TEXT "运行 Cairn ${TO_VER}"',
        "!insertmacro MUI_PAGE_FINISH",
        "!insertmacro MUI_LANGUAGE \"SimpChinese\"",
        "",
        # 手动双击时没有 /D=，安装目录得自己找。electron-builder 写的卸载项里
        # `UninstallString` 带着真实路径（`"D:\...\Cairn\Uninstall Cairn.exe" /currentuser`），
        # 取最后一个反斜杠之前的部分就是安装目录。
        # 客户端自己下载时会带 /D=，$INSTDIR 已是真目录 —— 与默认值不同就整段跳过。
        "Function .onInit",
        '  StrCmp "$INSTDIR" "$LOCALAPPDATA\\Programs\\Cairn" 0 oninit_done',
        "  StrCpy $R0 0",
        "  oninit_loop:",
        '    EnumRegKey $R1 HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall" $R0',
        '    StrCmp $R1 "" oninit_done',
        "    IntOp $R0 $R0 + 1",
        '    ReadRegStr $R2 HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\$R1" "DisplayName"',
        '    StrCmp $R2 "Cairn ${FROM_VER}" 0 oninit_loop',
        '    ReadRegStr $R3 HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\$R1" "UninstallString"',
        '    StrCmp $R3 "" oninit_done',
        "    StrCpy $R4 0",
        "    StrCpy $R5 0",
        "    StrLen $R6 $R3",
        "    oninit_scan:",
        "      StrCmp $R5 $R6 oninit_cut",
        "      StrCpy $R7 $R3 1 $R5",
        '      StrCmp $R7 "\\" 0 oninit_next',
        "      StrCpy $R4 $R5",
        "      oninit_next:",
        "      IntOp $R5 $R5 + 1",
        "      Goto oninit_scan",
        "    oninit_cut:",
        "    StrCpy $R3 $R3 $R4",
        "    StrCpy $R8 $R3 1",
        '    StrCmp $R8 \'"\' 0 oninit_use',
        '    StrCpy $R3 $R3 "" 1',
        "    oninit_use:",
        '    IfFileExists "$R3\\Cairn.exe" 0 oninit_done',
        "    StrCpy $INSTDIR $R3",
        "  oninit_done:",
        "FunctionEnd",
        "",
        'Section "更新" SecUpdate',
        # 覆盖写：安装目录由调用方用 /D= 指过来，默认值只是「手动双击」时的兜底
        "  SetOverwrite on",
        '  IfFileExists "$INSTDIR\\Cairn.exe" 0 notfound',
        '  DetailPrint "把 ${FROM_VER} 的文件换成 ${TO_VER}（只写变化的文件）"',
    ]
    for parent, rels in groups.items():
        target = '"$INSTDIR' + (f'\\{nsi_escape(parent)}' if parent else "") + '"'
        lines.append(f"  SetOutPath {target}")
        for rel in sorted(rels):
            src = str(app_dir / rel)   # NSIS 不认正斜杠
            lines.append(f'  File "{nsi_escape(src)}"')
    for rel in deleted:
        win = rel.replace("/", "\\")      # Delete 同样只认反斜杠
        lines.append(f'  Delete "$INSTDIR\\{nsi_escape(win)}"')
    lines += [
        "  Goto done",
        "  notfound:",
        '    MessageBox MB_ICONSTOP "没有在 $INSTDIR 找到 Cairn。'
        '请用完整安装包升级，或者把本更新包放到安装目录旁边再运行。"',
        "    Abort",
        "  done:",
        '  DetailPrint "更新完成：${TO_VER}"',
        "SectionEnd",
        "",
    ]
    # NSIS 认 BOM：`Unicode true` 的脚本不带 BOM，中文会被判成坏编码
    script.write_text("\r\n".join(lines), encoding="utf-8-sig")
    print(f"  NSIS 脚本：{script}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True, type=Path, help="上一版 win-unpacked")
    ap.add_argument("--new", required=True, type=Path, help="本版 win-unpacked")
    ap.add_argument("--out", required=True, type=Path, help="输出 patch.exe")
    ap.add_argument("--from", dest="fr", required=True, help="旧版本号")
    ap.add_argument("--to", required=True, help="新版本号")
    ap.add_argument("--work", type=Path, default=None, help="中间文件目录")
    args = ap.parse_args()

    for d in (args.old, args.new):
        if not d.is_dir():
            print(f"FAIL 目录不存在：{d}")
            return 2

    print(f"比较 {args.old} → {args.new}")
    old = scan(args.old)
    new = scan(args.new)
    if not new:
        print("FAIL 新目录是空的")
        return 2

    changed: list[str] = []
    skipped_shell = False
    for rel, (size, digest) in sorted(new.items()):
        if rel not in old:
            changed.append(rel)
            continue
        if old[rel][1] == digest:
            continue
        if rel == SHELL_EXE and not differs_meaningfully(args.old / rel, args.new / rel):
            # 只是 PE 版本资源变了：留着旧 exe 反而少下 250 MB，功能一致。
            # 代价是文件属性里的版本号旧 —— 界面上的版本取自后端 /api/version，不受影响。
            skipped_shell = True
            continue
        changed.append(rel)
    deleted = sorted(set(old) - set(new))

    changed_bytes = sum(new[r][0] for r in changed)
    total_bytes = sum(v[0] for v in new.values())
    print(f"  变化 {len(changed)} 个文件 / 共 {len(new)} 个；未压缩 {changed_bytes/1e6:.1f} MB"
          f"（全量 {total_bytes/1e6:.1f} MB）")
    if deleted:
        print(f"  要删掉的 {len(deleted)} 个：{', '.join(deleted[:5])}"
              + (" …" if len(deleted) > 5 else ""))
    if skipped_shell:
        print(f"  跳过 {SHELL_EXE}：只有版本资源变了，带上它等于白下 250 MB")
    if not changed:
        print("没有变化，不用打补丁")
        return 0

    makensis = find_makensis()
    if not makensis:
        print("FAIL 找不到 makensis。先跑一次 `cd desktop && npm run dist` 把 NSIS 拉到缓存里。")
        return 2

    work = args.work or args.out.parent / "_patch"
    work.mkdir(parents=True, exist_ok=True)
    script = work / f"patch-{args.fr}-to-{args.to}.nsi"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    build_nsi(script, args.out.resolve(), changed, deleted, args.new.resolve(),
              args.fr, args.to)

    r = subprocess.run([str(makensis), "/V2", "/INPUTCHARSET", "UTF8",
                        "/OUTPUTCHARSET", "UTF8", str(script)], capture_output=True)
    if r.returncode != 0:
        print("FAIL makensis 失败")
        # makensis 在中文 Windows 上按 GBK 输出，别当 UTF-8 解
        print((r.stdout or b"").decode("utf-8", "replace")[-1500:])
        print((r.stderr or b"").decode("utf-8", "replace")[-1500:])
        return 1
    size = args.out.stat().st_size
    print(f"\nOK {args.out}  {size/1e6:.1f} MB"
          f"（完整包对比：{changed_bytes/1e6:.1f} MB 未压缩内容）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
