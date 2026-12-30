import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/latex/scripts'))
sys.path.insert(0, str(ROOT / 'scripts'))
import latex_paper as lp
import submission_freeze as sf


class SchoolProfileTests(unittest.TestCase):
    def test_profile_preserves_generic_and_rejects_conflicting_template(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            school = lp.prepare_project(root / 'school', profile='school')
            generic = lp.prepare_project(root / 'generic')
            self.assertTrue((root / 'school/school-layout.sty').is_file())
            self.assertTrue((root / 'generic/references.bib').is_file())
            self.assertNotEqual(school['template'], generic['template'])
            manifest = json.loads((root / 'school/latex-project.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['profile'], 'school')
            for kwargs in ({'contest': 'mcm-icm'}, {'template_path': root / 'school'}):
                with self.assertRaises(ValueError):
                    lp.prepare_project(root / 'bad', profile='school', **kwargs)

    def test_school_template_uses_recognized_content_not_macro_definitions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lp.prepare_project(root / 'paper', profile='school')
            report = lp.inspect_paper(root / 'paper/main.tex', require_pdf=False)
            self.assertEqual(report['metrics']['figures'], 1)
            self.assertEqual(report['metrics']['tables'], 1)
            self.assertNotIn('缺少摘要环境', report['issues'])
            self.assertFalse(any('缺少 caption' in issue for issue in report['issues']))
            self.assertFalse(any('没有表格数据' in issue for issue in report['issues']))
            # 空白模板仍不能作为完成论文通过，示例来源也不能冒充真实引用。
            self.assertFalse(report['passed'])
            self.assertTrue(any('模板占位符' in issue for issue in report['issues']))
            self.assertTrue(any('手工参考文献未被正文引用' in issue for issue in report['issues']))

    def test_appendix_does_not_satisfy_minimum_body_pages(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            main = root / 'main.tex'
            main.write_text(r'\begin{document}\begin{abstract}a\keywords{x}\end{abstract}'
                            r'\section{Body}b\appendix\section{Code}c\end{document}', encoding='utf-8')
            pdf = root / 'paper.pdf'
            pdf.write_bytes(b'fixture')
            audit = dict(pages=30, issues=[], _page_texts=['abstract'] + ['body'] * 3 + ['Code'] + ['tail'] * 25)
            with patch.object(lp, '_audit_pdf', side_effect=lambda *a, **k: copy.deepcopy(audit)), \
                 patch.object(lp, '_verify_pdf_binding', return_value=({}, [])):
                report = lp.inspect_paper(main, pdf_path=pdf, min_pages=20)
            self.assertEqual(report['body_pages'], 3)
            self.assertEqual(report['quality_pages'], 3)
            self.assertTrue(any('正文页数 3' in issue for issue in report['issues']))

    def test_unknown_appendix_boundary_blocks_minimum_page_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            main = root / 'main.tex'
            main.write_text(r'\begin{document}\begin{abstract}a\keywords{x}\end{abstract}'
                            r'\appendix\section{Code}c\end{document}', encoding='utf-8')
            pdf = root / 'paper.pdf'
            pdf.write_bytes(b'fixture')
            with patch.object(lp, '_audit_pdf', return_value=dict(pages=30, issues=[], _page_texts=['unrelated'] * 30)), \
                 patch.object(lp, '_verify_pdf_binding', return_value=({}, [])):
                report = lp.inspect_paper(main, pdf_path=pdf, min_pages=20)
            self.assertIsNone(report['quality_pages'])
            self.assertTrue(any('无法自动定位附录' in issue for issue in report['issues']))


class FreezeTests(unittest.TestCase):
    def test_freeze_verify_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            # 制造带可提取文字的测试 PDF，不调用实际比赛材料。
            from pypdf import PdfWriter
            from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
            writer = PdfWriter()
            page = writer.add_blank_page(width=595, height=842)
            font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
            page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
            stream = DecodedStreamObject()
            stream.set_data(b'BT /F1 12 Tf 50 700 Td (Test only) Tj ET')
            page[NameObject('/Contents')] = writer._add_object(stream)
            writer.write(root / 'paper.pdf')
            with ZipFile(root / 'support.zip', 'w') as archive:
                archive.writestr('code/main.py', 'print(1)')
            original = sf.freeze(root, 'paper.pdf', 'support.zip', 'state/freeze.json')
            self.assertEqual(original, sf.verify(root, 'state/freeze.json'))
            with self.assertRaises(FileExistsError):
                sf.freeze(root, 'paper.pdf', 'support.zip', 'state/freeze.json')
            with ZipFile(root / 'support.zip', 'a') as archive:
                archive.writestr('extra.txt', 'changed')
            with self.assertRaisesRegex(ValueError, '已改变'):
                sf.verify(root, 'state/freeze.json')

    def test_rejects_traversal_empty_and_oversized_archives(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaises(ValueError):
                sf.inside(root, '../outside')
            with ZipFile(root / 'bad.zip', 'w') as archive:
                archive.writestr('../escape.txt', 'x')
            with self.assertRaisesRegex(ValueError, '不安全路径'):
                sf.record(root, 'bad.zip', 'zip', 20_000_000)
            with self.assertRaisesRegex(ValueError, '大小'):
                sf.record(root, 'bad.zip', 'zip', 1)
            with ZipFile(root / 'empty.zip', 'w'):
                pass
            with self.assertRaisesRegex(ValueError, '为空'):
                sf.record(root, 'empty.zip', 'zip', 20_000_000)


if __name__ == '__main__':
    unittest.main()
