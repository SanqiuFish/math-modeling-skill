"""本地冻结/复核最终 PDF 与 ZIP；不登录、不上传、不修改提交文件。"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile


def inside(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError('文件必须位于项目根目录内')
    return path


def record(root: Path, relative: str, kind: str, max_bytes: int) -> dict:
    path = inside(root, relative)
    size = path.stat().st_size
    if not 0 < size <= max_bytes:
        raise ValueError(f'{relative}: 大小 {size} 不在 1..{max_bytes} 字节内')
    data = path.read_bytes()
    if kind == 'pdf':
        if path.suffix.lower() != '.pdf' or not data.startswith(b'%PDF-'):
            raise ValueError('论文必须为 PDF')
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted or not reader.pages:
            raise ValueError('PDF 加密或没有页面')
        if not any((page.extract_text() or '').strip() for page in reader.pages):
            raise ValueError('PDF 没有可提取文字，需检查是否为扫描图片')
        detail = {'pages': len(reader.pages)}
    else:
        if path.suffix.lower() != '.zip':
            raise ValueError('自动归档检查仅支持 ZIP；RAR 须单独验证')
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if not any(not entry.is_dir() for entry in entries):
                raise ValueError('支撑材料 ZIP 为空')
            for entry in entries:
                name = entry.filename.replace('\\', '/')
                if name.startswith('/') or ':' in name or '..' in name.split('/'):
                    raise ValueError(f'ZIP 含不安全路径：{name}')
            if archive.testzip() is not None:
                raise ValueError('ZIP 完整性检查失败')
            detail = {'files': [entry.filename for entry in entries if not entry.is_dir()]}
    # 文件被检查程序或并发写入改变时，不能冻结旧哈希。
    if data != path.read_bytes():
        raise ValueError(f'{relative}: 检查期间文件发生变化')
    return dict(path=path.relative_to(root).as_posix(), kind=kind, size=size,
                md5=hashlib.md5(data).hexdigest(), sha256=hashlib.sha256(data).hexdigest(), **detail)


def freeze(root: Path, pdf: str, support: str, manifest: str, max_bytes: int = 20_000_000) -> dict:
    if max_bytes <= 0:
        raise ValueError('max_bytes 必须为正数')
    root = root.resolve()
    target = inside(root, manifest)
    if target.exists():
        raise FileExistsError('冻结清单已存在；变更后使用新清单名称，保留旧证据')
    records = [record(root, pdf, 'pdf', max_bytes), record(root, support, 'zip', max_bytes)]
    result = dict(schema_version=1, frozen_at=datetime.now(timezone.utc).isoformat(),
                  max_bytes=max_bytes, files=records)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    return result


def verify(root: Path, manifest: str) -> dict:
    root = root.resolve()
    data = json.loads(inside(root, manifest).read_text(encoding='utf-8'))
    files = data.get('files')
    if data.get('schema_version') != 1 or not isinstance(files, list) or len(files) != 2:
        raise ValueError('冻结清单结构无效')
    if sorted(item['kind'] for item in files) != ['pdf', 'zip']:
        raise ValueError('清单必须包含一个 PDF 和一个 ZIP')
    for previous in files:
        current = record(root, previous['path'], previous['kind'], data['max_bytes'])
        if current != previous:
            raise ValueError(f"冻结文件已改变：{previous['path']}；不得沿用旧 MD5")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze', 'verify'])
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--pdf')
    parser.add_argument('--support')
    parser.add_argument('--max-bytes', type=int, default=20_000_000)
    args = parser.parse_args()
    try:
        if args.action == 'freeze':
            if not args.pdf or not args.support:
                raise ValueError('freeze 需要 --pdf 与 --support')
            result = freeze(args.root, args.pdf, args.support, args.manifest, args.max_bytes)
        else:
            result = verify(args.root, args.manifest)
        print(json.dumps({'passed': True, **result}, ensure_ascii=False, indent=2))
        return 0
    except Exception as error:
        print(json.dumps({'passed': False, 'error': str(error)}, ensure_ascii=False))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
