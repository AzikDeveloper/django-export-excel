import xlwt

from django_export_excel.styles import Style
from django_export_excel import colors


class TestStyle:
    def test_defaults(self):
        style = Style()
        assert style.bold is False
        assert style.italic is False
        assert style.underline is False
        assert style.font_color == colors.BLACK
        assert style.font_size is None
        assert style.height is None
        assert style.background_color == colors.WHITE
        assert style.rotate_90 is False
        assert style.center_text is True

    def test_font_size_multiplied(self):
        style = Style(font_size=20)
        assert style.font_size == 200

    def test_height_multiplied(self):
        style = Style(height=50)
        assert style.height == 500

    def test_font_size_none(self):
        style = Style(font_size=None)
        assert style.font_size is None

    def test_height_none(self):
        style = Style(height=None)
        assert style.height is None

    def test_xlw_style_returns_xfstyle(self):
        style = Style(bold=True, font_size=20, height=50)
        xf = style.xlw_style
        assert isinstance(xf, xlwt.XFStyle)
        assert xf.font.bold is True
        assert xf.font.height == 200

    def test_xlw_style_borders(self):
        style = Style(font_size=10, height=10)
        xf = style.xlw_style
        assert xf.borders.top == xlwt.Borders.THIN
        assert xf.borders.bottom == xlwt.Borders.THIN
        assert xf.borders.right == xlwt.Borders.THIN
        assert xf.borders.left == xlwt.Borders.THIN

    def test_xlw_style_centered(self):
        style = Style(font_size=10, height=10, center_text=True)
        xf = style.xlw_style
        assert xf.alignment.horz == xlwt.Alignment.HORZ_CENTER
        assert xf.alignment.vert == xlwt.Alignment.VERT_CENTER

    def test_xlw_style_not_centered(self):
        style = Style(font_size=10, height=10, center_text=False)
        xf = style.xlw_style
        assert xf.alignment.horz != xlwt.Alignment.HORZ_CENTER

    def test_xlw_style_rotated(self):
        style = Style(font_size=10, height=10, rotate_90=True)
        xf = style.xlw_style
        assert xf.alignment.rota == 90

    def test_custom_xlwt_style_passthrough(self):
        custom = xlwt.XFStyle()
        custom.font.bold = True
        style = Style(xlwt_style=custom)
        assert style.xlw_style is custom

    def test_xlw_style_background_color(self):
        style = Style(font_size=10, height=10, background_color=colors.RED)
        xf = style.xlw_style
        assert xf.pattern.pattern == xlwt.Pattern.SOLID_PATTERN
        assert xf.pattern.pattern_fore_colour == colors.RED

    def test_xlw_style_cached(self):
        style = Style(font_size=10, height=10)
        xf1 = style.xlw_style
        xf2 = style.xlw_style
        assert xf1 is xf2
