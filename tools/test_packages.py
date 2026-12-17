"""Run against built ZIPs. Mutations occur only in a temporary copy."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import package_nd as pkg


class Packages(unittest.TestCase):
    def test_tamper(self):
        for product in pkg.PRODUCTS:
            src = pkg.archive(product)
            for target in (pkg.ENTRY, 'SKILL.md', 'principles/ai-tells-ko.md'):
                with self.subTest(product=product, target=target), tempfile.TemporaryDirectory() as folder:
                    with patch.object(pkg, 'DEST', Path(folder)):
                        with zipfile.ZipFile(src) as original, zipfile.ZipFile(pkg.archive(product), 'w') as copy:
                            for name in original.namelist():
                                data = original.read(name)
                                if name == src.stem+'/'+target:
                                    data += b'\n# altered'
                                copy.writestr(name, data)
                        with self.assertRaisesRegex(ValueError, 'nd-slop-'):
                            pkg.verify(product)

    def test_shared_engine(self):
        def scripts(product):
            with zipfile.ZipFile(pkg.archive(product)) as z:
                return {name.split('/',1)[1]: z.read(name)
                        for name in z.namelist() if name.endswith('.py')}
        self.assertEqual(len(scripts('personal')),5)
        self.assertEqual(scripts('personal'), scripts('enterprise'))


if __name__ == '__main__':
    unittest.main()
