#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import os
import sqlite3

from ..io import NMSQLIO

__all__ = ['SQLite']

class SQLite(NMSQLIO):
    __slots__ = ()
    def __init__(self, dbPath="", **kwargs):
        database = super()._database
        if database:
            database += '.sqlite3'
        if dbPath:
            database = dbPath
        connection = sqlite3.connect(database, check_same_thread=False, **kwargs)
        connection.row_factory = sqlite3.Row
        #connection.enable_load_extension(True)
        #connection.load_extension('mod_spatialite')
        super().__init__(database, connection)

    @property
    def columns(self):
        cols = self.show_columns(printty=False)
        return [col[1] for col in cols]

    def insert(self, *values, placeholder='?'):
        return super().insert(*values, placeholder=placeholder)

    def truncate(self):
        return super.delete()

    def show_databases(self, printty=True):
        db_path = os.path.abspath(self.database)
        if printty:
            print(db_path)
        return db_path

    def show_tables(self, printty=True):
        self.sql = "SELECT name FROM main.sqlite_master WHERE type='table';"
        return super().show_tables(printty=printty)

    def show_columns(self, printty=True):
        self._pragma_table_info()
        return super().show_columns(printty=printty)

    def show_create(self, printty=True):
        sql = "SELECT name, sql FROM main.sqlite_master WHERE type='table' AND name='{0}';"
        self.sql = sql.format(self._table)
        return super().show_create(printty=printty)

    def _pragma_table_info(self):
        sql = "PRAGMA table_info({0});"
        self.sql = sql.format(self._table)

    def pragma_table_info(self, printty=True):
        '''
        Examples
        --------
        >>> db.table.pragma_table_info()
        '''
        self._pragma_table_info()
        return self.execute(printty=printty)

    def copy_to_table(self, table: str):
        '''
        Examples
        --------
        >>> db.table.copy_to_table("newtable")
        '''
        sql = "CREATE TABLE IF NOT EXISTS {0} AS SELECT * FROM {1};"
        self.sql = sql.format(table, self._table)
        self.execute()
        self.show_tables()
