import pytest

from django_export_excel.table import _get_deep_attr, Column, Table, TableMeta
from django_export_excel.styles import Style
from django_export_excel.exceptions import (
    NotUniqueExcelColumnException,
    ProgrammingError,
    TableDoesNotHaveColumnException,
)
from django_export_excel import colors

from tests.models import Person


# --- _get_deep_attr tests ---


class TestGetDeepAttr:
    def test_simple_attribute(self):
        class Obj:
            name = "Alice"

        assert _get_deep_attr(Obj(), "name") == "Alice"

    def test_nested_attribute(self):
        class Inner:
            value = 42

        class Outer:
            inner = Inner()

        assert _get_deep_attr(Outer(), "inner.value") == 42

    def test_missing_attribute_returns_none(self):
        class Obj:
            pass

        assert _get_deep_attr(Obj(), "nonexistent") is None

    def test_missing_nested_attribute_returns_none(self):
        class Obj:
            pass

        assert _get_deep_attr(Obj(), "a.b.c") is None

    def test_callable_attribute_is_called(self):
        class Obj:
            def greet(self):
                return "hello"

        assert _get_deep_attr(Obj(), "greet") == "hello"

    def test_none_in_chain_returns_none(self):
        class Obj:
            middle = None

        assert _get_deep_attr(Obj(), "middle.end") is None


# --- Column tests ---


class TestColumn:
    def test_init_with_explicit_header_name(self):
        col = Column(header_name="Name", width=20)
        assert col._header_name == "Name"
        assert col.width == 2000

    def test_init_width_none(self):
        col = Column(header_name="Test")
        assert col.width is None

    def test_init_width_value(self):
        col = Column(header_name="Test", width=50)
        assert col.width == 5000

    def test_header_name_raises_before_setup(self):
        col = Column()
        with pytest.raises(ProgrammingError):
            _ = col.header_name

    def test_header_name_from_verbose_name(self):
        """Column auto-generates header from model field verbose_name."""

        class TestTable(Table):
            first_name = Column(width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        table = TestTable()
        assert table.columns["first_name"].header_name == "First name"

    def test_header_name_fallback_to_column_name(self):
        """When field doesn't exist on model, falls back to column_name.capitalize()."""

        class TestTable(Table):
            custom = Column(width=20, source="nonexistent_field")

            class Meta(TableMeta):
                model = Person
                columns = ["custom"]

        table = TestTable()
        assert table.columns["custom"].header_name == "Custom"

    def test_source_defaults_to_column_name(self):
        class TestTable(Table):
            first_name = Column(header_name="Name", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        table = TestTable()
        assert table.columns["first_name"].source == "first_name"

    def test_explicit_source(self):
        class TestTable(Table):
            name = Column(header_name="Name", width=20, source="first_name")

            class Meta(TableMeta):
                model = Person
                columns = ["name"]

        table = TestTable()
        assert table.columns["name"].source == "first_name"

    def test_to_representation_simple(self):
        class TestTable(Table):
            first_name = Column(header_name="Name", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        table = TestTable()
        person = Person(first_name="Alice", last_name="Smith")
        assert table.columns["first_name"].to_representation(person) == "Alice"

    def test_to_representation_none_returns_none_text(self):
        class TestTable(Table):
            age = Column(header_name="Age", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["age"]
                none_text = "N/A"

        table = TestTable()
        person = Person(first_name="Alice", age=None)
        assert table.columns["age"].to_representation(person) == "N/A"

    def test_to_representation_with_dehydrate(self):
        class TestTable(Table):
            full = Column(header_name="Full Name", width=30, dehydrate=True)

            class Meta(TableMeta):
                model = Person
                columns = ["full"]

            def get_full(self, obj):
                return f"{obj.first_name} {obj.last_name}"

        table = TestTable()
        person = Person(first_name="Alice", last_name="Smith")
        assert table.columns["full"].to_representation(person) == "Alice Smith"

    def test_to_representation_with_source(self):
        class TestTable(Table):
            name = Column(header_name="Name", width=20, source="first_name")

            class Meta(TableMeta):
                model = Person
                columns = ["name"]

        table = TestTable()
        person = Person(first_name="Bob")
        assert table.columns["name"].to_representation(person) == "Bob"

    def test_to_representation_callable_source(self):
        class TestTable(Table):
            name = Column(header_name="Full", width=20, source="full_name")

            class Meta(TableMeta):
                model = Person
                columns = ["name"]

        table = TestTable()
        person = Person(first_name="Alice", last_name="Smith")
        assert table.columns["name"].to_representation(person) == "Alice Smith"


# --- TableMeta tests ---


class TestTableMeta:
    def test_defaults(self):
        meta = TableMeta()
        assert meta.model is None
        assert meta.columns == []
        assert meta.none_text == "-"

    def test_columns_none_becomes_empty_list(self):
        meta = TableMeta()
        assert meta.columns == []

    def test_default_styles_exist(self):
        meta = TableMeta()
        assert isinstance(meta.header_style, Style)
        assert isinstance(meta.row_style, Style)


# --- Table tests ---


class TestTable:
    def test_basic_table(self):
        class SimpleTable(Table):
            first_name = Column(header_name="Name", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        table = SimpleTable()
        assert "first_name" in table.columns
        assert len(table.columns) == 1

    def test_multiple_columns(self):
        class MultiTable(Table):
            first_name = Column(header_name="First", width=20)
            last_name = Column(header_name="Last", width=20)
            email = Column(header_name="Email", width=30)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name", "last_name", "email"]

        table = MultiTable()
        assert len(table.columns) == 3

    def test_duplicate_columns_raises(self):
        with pytest.raises(NotUniqueExcelColumnException):

            class DupTable(Table):
                first_name = Column(header_name="Name", width=20)

                class Meta(TableMeta):
                    model = Person
                    columns = ["first_name", "first_name"]

            DupTable()

    def test_missing_column_raises(self):
        with pytest.raises(TableDoesNotHaveColumnException):

            class BadTable(Table):
                class Meta(TableMeta):
                    model = Person
                    columns = ["nonexistent"]

            BadTable()

    def test_context_passed_through(self):
        class SimpleTable(Table):
            first_name = Column(header_name="Name", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        ctx = {"key": "value"}
        table = SimpleTable(context=ctx)
        assert table.context == ctx

    def test_context_defaults_to_empty_dict(self):
        class SimpleTable(Table):
            first_name = Column(header_name="Name", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["first_name"]

        table = SimpleTable()
        assert table.context == {}

    def test_no_meta_uses_default(self):
        class NoMetaTable(Table):
            pass

        table = NoMetaTable()
        assert isinstance(table.meta, TableMeta)
        assert table.columns == {}

    def test_column_order_preserved(self):
        class OrderedTable(Table):
            email = Column(header_name="Email", width=30)
            first_name = Column(header_name="First", width=20)
            last_name = Column(header_name="Last", width=20)

            class Meta(TableMeta):
                model = Person
                columns = ["email", "first_name", "last_name"]

        table = OrderedTable()
        assert list(table.columns.keys()) == ["email", "first_name", "last_name"]
