import io
import pytest
import xlrd

from django_export_excel.exporter import Counter, ModelExcelExporter
from django_export_excel.table import Table, Column, TableMeta
from django_export_excel.styles import Style
from django_export_excel import colors

from tests.models import Person


# --- Counter tests ---


class TestCounter:
    def test_init(self):
        c = Counter(5)
        assert c.counter == 5
        assert c.start == 5

    def test_add(self):
        c = Counter(0)
        result = c.add(3)
        assert result == 3
        assert c.counter == 3

    def test_add_multiple(self):
        c = Counter(0)
        c.add(1)
        c.add(1)
        c.add(1)
        assert c.counter == 3


# --- Helper fixtures ---


class SimpleTable(Table):
    first_name = Column(header_name="First Name", width=20)
    last_name = Column(header_name="Last Name", width=20)

    class Meta(TableMeta):
        model = Person
        columns = ["first_name", "last_name"]
        header_style = Style(bold=True, font_size=12, height=30, background_color=colors.SEA_GREEN, font_color=colors.WHITE)
        row_style = Style(bold=False, font_size=10, height=20)
        none_text = "-"


class SimpleExporter(ModelExcelExporter):
    table_class = SimpleTable
    file_name = "test_export"
    sheet_name = "test"


class NumberedExporter(ModelExcelExporter):
    table_class = SimpleTable
    file_name = "test_numbered"
    sheet_name = "test"
    include_row_number = True


def _save_and_read(exporter):
    """Save exporter to bytes and read back with xlrd."""
    buf = io.BytesIO()
    exporter.save(buf)
    buf.seek(0)
    return xlrd.open_workbook(file_contents=buf.read())


def _make_people():
    """Create a list of unsaved Person instances."""
    return [
        Person(first_name="Alice", last_name="Smith", email="alice@example.com", age=30),
        Person(first_name="Bob", last_name="Jones", email="bob@example.com", age=25),
        Person(first_name="Charlie", last_name="Brown", email="charlie@example.com", age=None),
    ]


# --- ModelExcelExporter tests ---


class TestModelExcelExporter:
    def test_table_class_required(self):
        with pytest.raises(ValueError, match="table_class must be set"):

            class BadExporter(ModelExcelExporter):
                pass

            BadExporter()

    def test_default_file_name(self):
        exporter = SimpleExporter()
        assert exporter.file_name == "test_export"

    def test_override_file_name(self):
        exporter = SimpleExporter(file_name="custom")
        assert exporter.file_name == "custom"

    def test_override_sheet_name(self):
        exporter = SimpleExporter(sheet_name="custom_sheet")
        assert exporter.sheet_name == "custom_sheet"

    def test_context_passed(self):
        ctx = {"user": "admin"}
        exporter = SimpleExporter(context=ctx)
        assert exporter.context == ctx

    def test_context_default(self):
        exporter = SimpleExporter()
        assert exporter.context == {}

    def test_generate_empty_queryset(self):
        exporter = SimpleExporter()
        exporter.generate([])
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)
        # Should have header row
        assert ws.nrows >= 1
        assert ws.cell_value(0, 0) == "First Name"
        assert ws.cell_value(0, 1) == "Last Name"

    def test_generate_with_data(self):
        exporter = SimpleExporter()
        people = _make_people()
        exporter.generate(people)
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)

        # Header row
        assert ws.cell_value(0, 0) == "First Name"
        assert ws.cell_value(0, 1) == "Last Name"

        # Data rows
        assert ws.cell_value(1, 0) == "Alice"
        assert ws.cell_value(1, 1) == "Smith"
        assert ws.cell_value(2, 0) == "Bob"
        assert ws.cell_value(2, 1) == "Jones"
        assert ws.cell_value(3, 0) == "Charlie"
        assert ws.cell_value(3, 1) == "Brown"

    def test_generate_with_row_numbers(self):
        exporter = NumberedExporter()
        people = _make_people()
        exporter.generate(people)
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)

        # Header row: "No", "First Name", "Last Name"
        assert ws.cell_value(0, 0) == "No"
        assert ws.cell_value(0, 1) == "First Name"
        assert ws.cell_value(0, 2) == "Last Name"

        # Data rows with row numbers
        assert ws.cell_value(1, 0) == 1.0  # xlrd reads numbers as floats
        assert ws.cell_value(1, 1) == "Alice"
        assert ws.cell_value(2, 0) == 2.0
        assert ws.cell_value(2, 1) == "Bob"

    def test_none_values_use_none_text(self):
        class AgeTable(Table):
            age = Column(header_name="Age", width=10)

            class Meta(TableMeta):
                model = Person
                columns = ["age"]
                header_style = Style(bold=True, font_size=12, height=30)
                row_style = Style(font_size=10, height=20)
                none_text = "N/A"

        class AgeExporter(ModelExcelExporter):
            table_class = AgeTable
            file_name = "ages"
            sheet_name = "test"

        exporter = AgeExporter()
        people = [Person(first_name="Alice", age=None)]
        exporter.generate(people)
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)
        assert ws.cell_value(1, 0) == "N/A"

    def test_save_to_file(self, tmp_path):
        exporter = SimpleExporter()
        exporter.generate(_make_people())
        filepath = str(tmp_path / "output.xls")
        exporter.save(filepath)
        wb = xlrd.open_workbook(filepath)
        ws = wb.sheet_by_index(0)
        assert ws.cell_value(0, 0) == "First Name"

    def test_save_default_name(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        exporter = SimpleExporter()
        exporter.generate([])
        exporter.save()
        wb = xlrd.open_workbook(str(tmp_path / "test_export.xls"))
        assert wb.sheet_by_index(0).cell_value(0, 0) == "First Name"

    def test_sheet_name(self):
        exporter = SimpleExporter()
        exporter.generate([])
        wb = _save_and_read(exporter)
        assert wb.sheet_names() == ["test"]

    def test_column_widths_set(self):
        exporter = SimpleExporter()
        exporter.generate(_make_people())
        # Column width should be set (20 * 100 = 2000)
        assert exporter._ws.col(0).width == 2000
        assert exporter._ws.col(1).width == 2000

    def test_data_starts_at_row_zero(self):
        """Verify headers are in row 0, data in row 1+."""
        exporter = SimpleExporter()
        exporter.generate(_make_people())
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)
        # Row 0 = headers, row 1 = first data row
        assert ws.cell_value(0, 0) == "First Name"
        assert ws.cell_value(1, 0) == "Alice"

    def test_dehydrate_column(self):
        class DehydrateTable(Table):
            full = Column(header_name="Full Name", width=30, dehydrate=True)

            class Meta(TableMeta):
                model = Person
                columns = ["full"]
                header_style = Style(bold=True, font_size=12, height=30)
                row_style = Style(font_size=10, height=20)

            def get_full(self, obj):
                return f"{obj.first_name} {obj.last_name}"

        class DehydrateExporter(ModelExcelExporter):
            table_class = DehydrateTable
            file_name = "dehydrate"
            sheet_name = "test"

        exporter = DehydrateExporter()
        exporter.generate([Person(first_name="Alice", last_name="Smith")])
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)
        assert ws.cell_value(1, 0) == "Alice Smith"

    def test_column_without_width(self):
        """Columns with no width should not crash."""

        class NoWidthTable(Table):
            first_name = Column(header_name="Name")

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]
                header_style = Style(bold=True, font_size=12, height=30)
                row_style = Style(font_size=10, height=20)

        class NoWidthExporter(ModelExcelExporter):
            table_class = NoWidthTable
            file_name = "no_width"
            sheet_name = "test"

        exporter = NoWidthExporter()
        exporter.generate([Person(first_name="Alice")])
        wb = _save_and_read(exporter)
        ws = wb.sheet_by_index(0)
        assert ws.cell_value(1, 0) == "Alice"
