from django_export_excel import colors


class TestColors:
    def test_color_values_are_integers(self):
        for name in dir(colors):
            if name.isupper():
                assert isinstance(getattr(colors, name), int)

    def test_known_colors(self):
        assert colors.BLACK == 0x08
        assert colors.WHITE == 0x09
        assert colors.RED == 0x0A
        assert colors.SEA_GREEN == 0x39
