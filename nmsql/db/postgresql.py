#!/usr/bin/env python3
#-*- coding: utf-8 -*-

from ..io import NMSQLIO

__all__ = ['PostgreSQL']

class PostgreSQL(NMSQLIO):
    __slots__ = ()
    def __init__(
        self,
        database="",
        *,
        host='127.0.0.1',
        port=5432,
        user='postgres',
        password='',
        **kwargs
    ):
        if not database:
            database = super()._database
        import psycopg
        connection = psycopg.connect(host=host, port=port,
                                     user=user, password=password,
                                     dbname=database, **kwargs)
        super().__init__(database, connection)

    def insert(self, *values, placeholder='%s'):
        return super().insert(*values, placeholder=placeholder)

    def show_databases(self, printty=True):
        self.sql = 'SELECT datname FROM pg_database;'
        return super().show_databases(printty=printty)

    def show_tables(self, printty=True):
        self.sql = "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname='public';"
        return super().show_tables(printty=printty)

    def show_columns(self, printty=True):
        sql = "SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_name='{}' ORDER BY ordinal_position;"
        self.sql = sql.format(self._table)
        return super().show_columns(printty=printty)

    def show_create(self, printty=True):
        sql = """
            WITH table_def AS (
                SELECT
                    'CREATE TABLE ' ||
                    pg_catalog.quote_ident(nspname) || '.' ||
                    pg_catalog.quote_ident(relname) ||
                    ' (\n' ||
                    string_agg(column_def, ',\n') || '\n);' as create_table
                FROM (
                    SELECT
                        c.table_schema,
                        c.table_name,
                        cl.relname,
                        ns.nspname,
                        '  ' ||
                        pg_catalog.quote_ident(c.column_name) || ' ' ||
                        pg_catalog.format_type(a.atttypid, a.atttypmod) ||
                        CASE WHEN c.is_nullable = 'NO' THEN ' NOT NULL' ELSE '' END ||
                        COALESCE(' DEFAULT ' || (
                            SELECT pg_catalog.pg_get_expr(adbin, adrelid)
                            FROM pg_catalog.pg_attrdef
                            WHERE adrelid = a.attrelid AND adnum = a.attnum
                        ), '') as column_def
                    FROM information_schema.columns c
                    JOIN pg_catalog.pg_attribute a
                        ON c.column_name = a.attname
                        AND a.attnum > 0
                        AND NOT a.attisdropped
                    JOIN pg_catalog.pg_class cl
                        ON a.attrelid = cl.oid
                    JOIN pg_catalog.pg_namespace ns
                        ON cl.relnamespace = ns.oid
                        AND ns.nspname = c.table_schema
                    WHERE c.table_name = '{0}'
                    ORDER BY c.ordinal_position
                ) cols
                GROUP BY nspname, relname
            ),
            constraints AS (
                SELECT
                    'ALTER TABLE ' ||
                    pg_catalog.quote_ident(nspname) || '.' ||
                    pg_catalog.quote_ident(relname) ||
                    ' ADD ' || pg_catalog.pg_get_constraintdef(c.oid) || ';' as add_constraint
                FROM pg_catalog.pg_constraint c
                JOIN pg_catalog.pg_class t ON c.conrelid = t.oid
                JOIN pg_catalog.pg_namespace ns ON t.relnamespace = ns.oid
                WHERE t.relname = '{0}'
            )
            SELECT create_table FROM table_def
            UNION ALL
            SELECT add_constraint FROM constraints;
        """
        self.sql = sql.format(self._table)
        return super().show_create(printty=printty)

    def copy_to_table(self, table: str, with_data=True):
        '''
        Examples
        --------
        >>> db.table.copy_to_table("newtable")
        '''
        sql = "CREATE TABLE IF NOT EXISTS {0} (LIKE {1} INCLUDING ALL);"
        self.sql = sql.format(table, self._table)
        self.execute()
        if with_data:
            sql = "INSERT INTO {0} SELECT * FROM {1};"
            self.sql = sql.format(table, self._table)
            self.execute()
