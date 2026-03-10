import pytest
from unittest.mock import MagicMock, patch

from django.contrib.admin import ModelAdmin
from django.http import HttpResponse

from django_export_excel.admin import ExportActionMixin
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


class TestExportActionMixin:
    def test_missing_exporter_class_raises(self):
        with pytest.raises(ValueError, match="excel_exporter_class"):

            class BadAdmin(ExportActionMixin, ModelAdmin):
                pass

            BadAdmin(Person, MagicMock())

    def test_get_excel_exporter(self):
        class GoodAdmin(ExportActionMixin, ModelAdmin):
            excel_exporter_class = PersonExporter

        admin = GoodAdmin(Person, MagicMock())
        exporter = admin.get_excel_exporter()
        assert isinstance(exporter, PersonExporter)

    def test_export_action_returns_response(self):
        class GoodAdmin(ExportActionMixin, ModelAdmin):
            excel_exporter_class = PersonExporter

        admin = GoodAdmin(Person, MagicMock())
        request = MagicMock()
        queryset = [Person(first_name="Alice")]
        response = admin.admin_export_to_excel_action(request, queryset)

        assert isinstance(response, HttpResponse)
        assert response["Content-Type"] == "application/ms-excel"
        assert 'filename="people.xls"' in response["Content-Disposition"]
        assert len(response.content) > 0

    def test_get_actions_includes_export(self):
        class GoodAdmin(ExportActionMixin, ModelAdmin):
            excel_exporter_class = PersonExporter

        admin = GoodAdmin(Person, MagicMock())
        request = MagicMock()
        actions = admin.get_actions(request)
        assert "admin_export_to_excel_action" in actions
