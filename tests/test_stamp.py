import unittest

from src.stamp import stamp


class StampTest(unittest.TestCase):
    def test_agrega_version_a_css_y_js(self):
        html = '<link href="../css/styles.css"><script src="js/site.js"></script>'
        self.assertEqual(
            stamp(html, "abc"),
            '<link href="../css/styles.css?v=abc"><script src="js/site.js?v=abc"></script>',
        )

    def test_reemplaza_version_previa_y_no_toca_otros_archivos(self):
        html = '<link href="css/styles.css?v=old"><a href="data/posts.json">'
        self.assertEqual(stamp(html, "new"), '<link href="css/styles.css?v=new"><a href="data/posts.json">')


if __name__ == "__main__":
    unittest.main()
