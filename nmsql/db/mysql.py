#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import pymysql
from pymysql.cursors import Cursor
from pymysql.cursors import SSCursor
from pymysql.cursors import DictCursor

from ..io import NMSQLIO

__all__ = ['MySQL']

class MySQL(NMSQLIO):
    __slots__ = ('ubfcursor')
    def __init__(
        self,
        database="",
        *,
        unbuffcursor=False,
        host='127.0.0.1',
        port=3306,
        user='root',
        password='',
        **kwargs
    ):
        self.ubfcursor = unbuffcursor
        if self.ubfcursor:
            kwargs.setdefault('cursorclass', SSCursor)
        if not database:
            database = super()._database
        connection = pymysql.connect(host=host, port=port,
                                     user=user, password=password,
                                     database=database, **kwargs)
        super().__init__(database, connection)

    def insert(self, *values, placeholder='%s'):
        return super().insert(*values, placeholder=placeholder)

    def show_databases(self, printty=True):
        self.sql = 'SHOW DATABASES;'
        return super().show_databases(printty=printty)

    def show_tables(self, printty=True):
        self.sql = 'SHOW TABLES;'
        return super().show_tables(printty=printty)

    def show_columns(self, printty=True):
        sql = "SHOW COLUMNS FROM {};"
        self.sql = sql.format(self._table)
        return super().show_columns(printty=printty)

    def show_create(self, printty=True):
        sql = "SHOW CREATE TABLE {0};"
        self.sql = sql.format(self._table)
        return super().show_create(printty=printty)

    def sqlize(self, sql: str, parameters=None):
        if self.ubfcursor:
            try:
                self._sqlize(sql, parameters)
            except Exception as e:
                raise e
        else:
            super().sqlize(sql, parameters)

    def _set_cursor(self, cursorclass):
        if type(self.cur) is cursorclass:
            return
        if self.cur:
            self.cur.close()
        self.cur = self.conn.cursor(cursorclass)
        self.ubfcursor = False

    def set_unbuffcursor(self):
        if self.ubfcursor:
            return
        self._set_cursor(SSCursor)
        self.ubfcursor = True

    def set_buffcursor(self):
        self._set_cursor(Cursor)

    def set_dictcursor(self):
        self._set_cursor(DictCursor)

    def use(self, database: str):
        '''
        Examples
        --------
        >>> db.use("dbname")
        '''
        self.database = database
        self.sql = "USE {0};".format(database)
        self.execute()
        print("\033[1mDatabase changed\033[0m")
        return self

    def switch_database(self, database: str):
        self.database = database
        self.conn.select_db(database)
        print("\033[1mDatabase changed\033[0m")
        return self

    def show_status(self, status=None):
        if status:
            self.sql = 'SHOW STATUS {0};'.format(status)
        else:
            self.sql = 'SHOW STATUS;'
        self.execute(printty=True)

    def describe(self, printty=True):
        sql = "DESCRIBE {0};"
        self.sql = sql.format(self._table)
        return self.execute(printty=printty)

    def copy_to_table(self, table: str, with_data=True):
        '''
        Examples
        --------
        >>> db.table.copy_to_table("newtable")
        '''
        sql = "CREATE TABLE IF NOT EXISTS {0} LIKE {1};"
        self.sql = sql.format(table, self._table)
        self.execute()
        if with_data:
            sql = "INSERT INTO {0} SELECT * FROM {1};"
            self.sql = sql.format(table, self._table)
            self.execute()
