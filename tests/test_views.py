from unittest.mock import MagicMock, PropertyMock

from django.http import HttpResponse

from django_export_excel.views import XLSExportMixin
from django_export_excel.exporter import ModelExcelExporter
from django_export_excel.table import Table, Column, TableMeta
from django_export_excel.styles import Style
from django_export_excel import colors

from tests.models import Person


class PersonTable(Table):
    first_name = Column(header_name="Name", width=20)

    class Meta(TableMeta):
        model = Person
        columns = ["first_name"]
        header_style = Style(bold=True, font_size=12, height=30, background_color=colors.SEA_GREEN, font_color=colors.WHITE)
        row_style = Style(font_size=10, height=20)


class PersonExporter(ModelExcelExporter):
    table_class = PersonTable
    file_name = "people"
    sheet_name = "main"


class TestXLSExportMixin:
    def test_get_file_name_from_attribute(self):
        mixin = XLSExportMixin()
        mixin.file_name = "custom_name"
        mixin.excel_exporter_class = PersonExporter
        assert mixin.get_file_name() == "custom_name"

    def test_get_file_name_from_exporter(self):
        mixin = XLSExportMixin()
        mixin.excel_exporter_class = PersonExporter
        assert mixin.get_file_name() == "people"

    def test_get_excel_exporter(self):
        mixin = XLSExportMixin()
        mixin.excel_exporter_class = PersonExporter
        exporter = mixin.get_excel_exporter()
        assert isinstance(exporter, PersonExporter)

    def test_export_returns_response(self):
        class TestView(XLSExportMixin):
            excel_exporter_class = PersonExporter

            def get_queryset(self):
                return [Person(first_name="Alice")]

            def filter_queryset(self, qs):
                return qs

        view = TestView()
        request = MagicMock()
        response = view.export(request)

        assert isinstance(response, HttpResponse)
        assert response["Content-Type"] == "application/ms-excel"
        assert 'filename="people.xls"' in response["Content-Disposition"]
        assert len(response.content) > 0
