__all__ = ["ModelExcelExporter"]

import xlwt
from django.utils.translation import gettext as _g
from django.utils.translation import gettext_lazy as _

from .table import Table


class Counter:
    def __init__(self, start):
        self.start = start
        self.counter = start

    def add(self, delta):
        self.counter += delta
        return self.counter


class ModelExcelExporter:
    table_class = None
    file_name = "results"
    sheet_name = _g("main")
    style_compression = 1
    include_row_number = False

    def __init__(self, context=None, sheet_name=None, file_name=None):
        self.context = context if context is not None else {}
        if sheet_name is not None:
            self.sheet_name = sheet_name

        if file_name is not None:
            self.file_name = file_name

        if self.table_class is None:
            raise ValueError(
                f"{self.__class__.__name__}.table_class must be set"
            )

        self._wb = xlwt.Workbook(self.style_compression)
        self._ws = self._wb.add_sheet(str(self.sheet_name))
        self._table = self.table_class(context=self.context)

    def generate(self, queryset):
        col_counter = Counter(0)
        row_counter = Counter(0)

        if self.include_row_number:
            self._put_cell(
                row_counter.counter,
                col_counter.counter,
                self._table.meta.header_style.xlw_style,
                str(_("No")),
            )
            col_counter.add(1)

        # headers
        self._ws.row(row_counter.counter).height_mismatch = True
        if self._table.meta.header_style.height is not None:
            self._ws.row(row_counter.counter).height = self._table.meta.header_style.height

        for column_name, column in self._table.columns.items():
            if column.width is not None:
                self._ws.col(col_counter.counter).width = column.width
            self._put_cell(
                row_counter.counter,
                col_counter.counter,
                self._table.meta.header_style.xlw_style,
                text=str(column.header_name),
            )
            col_counter.add(1)
        col_counter.counter = 0
        row_counter.add(1)

        # data
        for i, obj in enumerate(queryset, start=1):
            if self._table.meta.row_style.height is not None:
                self._ws.row(row_counter.counter).height_mismatch = True
                self._ws.row(row_counter.counter).height = self._table.meta.row_style.height

            if self.include_row_number:
                self._put_cell(
                    row_counter.counter,
                    col_counter.counter,
                    self._table.meta.row_style.xlw_style,
                    text=i,
                )
                col_counter.add(1)

            for column_name, column in self._table.columns.items():
                self._put_cell(
                    row_counter.counter,
                    col_counter.counter,
                    self._table.meta.row_style.xlw_style,
                    text=str(column.to_representation(obj)),
                )
                col_counter.add(1)
            row_counter.add(1)
            col_counter.counter = 0

    def _put_cell(self, row, col, style, text):
        self._ws.write(row, col, text, style)

    def save(self, stream_or_name=None):
        if stream_or_name is None:
            stream_or_name = f"{self.file_name}.xls"
        return self._wb.save(stream_or_name)
