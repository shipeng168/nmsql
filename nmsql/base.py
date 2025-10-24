#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import re
import base64
import inspect
import threading
from tabulate import tabulate

__all__ = ['NMSQL']

class NMSQL(object):
    __slots__ = ('database','_table','sql','issaving','parameters','conn','cur','lock')
    def __init__(self, database, connection):
        self.database = database
        self.conn = connection
        self.cur = self.conn.cursor()
        self.lock = threading.Lock()
        self.issaving = False
        self.sql = ''
        self._table = ''
        self.parameters = ()

    def __getattr__(self, table):
        self._table = table
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        del exc_info
        self.close()

    def close(self):
        self.cur.close()
        self.conn.close()

    @property
    def _database(self):
        '''
        Examples
        --------
        >>> from nmsql import SQLite
        >>> db = SQLite()  # var db is database name
        '''
        try:
            frame = inspect.stack()[2:][:1][0].code_context
            return list(frame)[0].split('=')[0].strip()
        except:
            return

    @property
    def tables(self):
        '''
        Examples
        --------
        >>> db.tables
        '''
        tables = self.show_tables(printty=False)
        return [table[0] for table in tables]

    @property
    def columns(self):
        '''
        Examples
        --------
        >>> db.table.columns
        '''
        cols = self.show_columns(printty=False)
        return [col[0] for col in cols]

    @property
    def description(self):
        headers = []
        if self.cur.description:
            headers = [t[0] for t in self.cur.description]
        return headers

    @staticmethod
    def chk_str(s):
        # char
        illegal_chars = r"@(){,~`^+*/|\&#;}"
        for ch in illegal_chars:
            if ch in str(s):
                raise ValueError("'{0}' error at '{1}'".format(s, ch))
        # string
        illegal_strs = [r'--', r'%%', r'<<', r'>>', r'==', r'''<'">''']
        for chs in illegal_strs:
            if chs in str(s):
                raise ValueError("'{0}' error at '{1}'".format(s, chs))
        # keyword
        compiles = [r'in \s*', r'is \s*', r'or \s*', r'and \s*', r'xor \s*', r'union\s*']
        for comp in compiles:
            r = re.findall(comp, str(s).lower())
            if r:
                raise ValueError("'{0}' error at '{1}'".format(s, ''.join(r)))
        # base64 encode
        try:
            if ' like ' in str(s):
                bs64 = str(s).split(' like ')[-1].strip("'%_")
            else:
                bs64 = str(s).split('=')[-1].strip()
            base64.b64decode(bs64).decode('utf-8')
        except Exception:
            return
        else:
            raise ValueError("'{0}' error at '{1}'".format(s, bs64))

    @staticmethod
    def printty(headers, args):
        if not args:
            return
        if isinstance(args, (list, tuple)):
            if isinstance(args[0], dict):
                tmplist = []
                for arg in args:
                    tmplist.append(tuple(arg.values()))
                args = tmplist
        print(tabulate(args, headers, tablefmt='psql',
                       numalign='left', stralign='left',
                       colalign=['left' for _ in headers],
                       missingval='NULL'))
                       #maxheadercolwidths=[len(h) for h in headers],
        print("%s rows in set\n" % str(len(args)))

    def _sqlize(self, sql: str, parameters=None):
        if parameters:
            self.parameters = parameters
        if self.parameters:
            if isinstance(self.parameters, list):
                self.cur.executemany(sql, self.parameters)
            else:
                self.cur.execute(sql, self.parameters)
            self.parameters = ()
        else:
            self.cur.execute(sql)

    def sqlize(self, sql: str, parameters=None):
        self.lock.acquire()
        try:
            self._sqlize(sql, parameters)
            self.conn.commit()
            rowcount = self.cur.rowcount
            key = sql.split(' ')[0].strip(';').title()
            if key == 'Select' and rowcount == 0:
                print("\033[1mEmpty set\033[0m\n")
            keys_silence = ['Use', 'Show', 'Select', 'Describe', 'Pragma', 'Begin', 'Commit']
            if key not in keys_silence:
                if rowcount >= 0:
                    print('%s OK, %s row affected\n' % (key, str(rowcount)))
                else:
                    print('%s OK\n' % key)
        except Exception as exc:
            try:
                self.conn.rollback()
            except Exception as e:
                raise e
            raise exc
        finally:
            self.lock.release()

    def fetchall(self, printty=False):
        try:
            rows = self.cur.fetchall()
            if printty:
                self.printty(self.description, rows)
            return rows
        except Exception:
            return

    def generetch(self):
        while True:
            row = self.cur.fetchone()
            if not row:
                break
            yield row

    def execute(self, printty=False, defetch=False, save=False) -> tuple:
        if self.sql:
            #print(self.sql)
            self.sqlize(self.sql)
            self.sql = ''
            if save:
                self.issaving = True
                return self
            if defetch:
                return self.generetch()
            else:
                return self.fetchall(printty)
        else:
            print('Nothing to execute')
            return ()

    def table(self, table: str):
        '''
        Examples
        --------
        >>> db.table("tablename").select().execute(printty=True)
        '''
        self._table = table
        return self

    def create(self, **kwargs):
        '''
        Examples
        --------
        >>> db.table.create(id="INT NOT NULL", name="VARCHAR(8) NOT NULL").execute()
        '''
        sql = 'CREATE TABLE IF NOT EXISTS {0}({1});'
        args = ''
        for k, v in kwargs.items():
            args += '{0} {1},'.format(k, v)
        self.sql = sql.format(self._table, args.strip(','))
        return self

    def show_create(self, printty):
        '''
        Examples
        --------
        >>> db.table.show_create()
        '''
        return self.execute(printty=printty)

    def show_databases(self, printty):
        '''
        Examples
        --------
        >>> db.show_databases()
        '''
        return self.execute(printty=printty)

    def show_tables(self, printty):
        '''
        Examples
        --------
        >>> db.show_tables()
        '''
        return self.execute(printty=printty)

    def show_columns(self, printty):
        '''
        Examples
        --------
        >>> db.table.show_columns()
        '''
        return self.execute(printty=printty)

    def describe(self, printty=True):
        '''
        Examples
        --------
        >>> db.table.describe()
        '''
        return self.show_columns(printty=printty)

    def alter(self, operation: str):
        '''
        Examples
        --------
        >>> db.table.alter("modify id INT").execute()
        '''
        sql = "ALTER TABLE {0} {1};"
        self.sql = sql.format(self._table, operation)
        return self

    def drop(self):
        '''
        Examples
        --------
        >>> db.table.drop().execute()
        '''
        sql = 'DROP TABLE {0};'
        self.sql = sql.format(self._table)
        return self

    def count(self):
        '''
        Examples
        --------
        >>> db.table.select().count().execute(printty=True)
        '''
        if self.sql:
            sql = "SELECT COUNT(1) COUNT FROM ({}) AS countable;".format(self.sql)
            self.sql = sql
        return self

    def distinct(self):
        '''
        Examples
        --------
        >>> db.table.select().distinct().execute(printty=True)
        '''
        if self.sql:
            self.sql = self.sql.replace("SELECT", "SELECT DISTINCT")
        return self

    def select(self, field=[]):
        '''
        Examples
        --------
        >>> db.table.select().execute(printty=True)
        >>> db.table.select("id, name").execute(printty=True)
        >>> db.table.select(["id", "name"]).execute(printty=True)
        >>> db.table.select("id").execute(save=True).save_to_csv()
        '''
        if field:
            if isinstance(field, str):
                self.sql = "SELECT {0} FROM {1}".format(field, self._table)
            else:
                self.sql = "SELECT {0} FROM {1}".format(','.join(field), self._table)
        else:
            self.sql = "SELECT * FROM {0}".format(self._table)
        return self

    def insert(self, *values, placeholder=''):
        '''
        Examples
        --------
        >>> db.table.insert([1, "user"]).execute()
        >>> db.table.insert({"id": 1, "name": "user"}).execute()
        >>> db.table.insert(["id", "name"], [1, "user"]).execute()
        >>> db.table.insert(["id", "name"], [(1, "user1"), (2, "user2")]).execute()
        '''
        if len(values) == 1:
            if isinstance(values[0], dict):
                kwargs = values[0]
                values = [[], []]
                for k, v in kwargs.items():
                    values[0].append(k)
                    values[1].append(v)
                self.parameters = tuple(values[1])
            elif isinstance(values[0], (list, tuple)):
                columns = (self.columns,)
                if not isinstance(values[0][0], tuple):
                    self.parameters = tuple(values[0])
                else:
                    self.parameters = values[0]
                values = columns
            else:
                err = "Error type params: params should be dict, list or tuple"
                raise TypeError(err)
        elif len(values) == 2:
            # transform to one or more tuples
            if isinstance(values[1], list):
                if isinstance(values[1][0], tuple):
                    self.parameters = values[1]
                else:
                    self.parameters = tuple(values[1])
            else:
                self.parameters = values[1]
        else:
            err = "Not match params: params should be two list"
            raise TypeError(err)
        sql = "INSERT INTO {0}({1}) VALUES({2});"
        self.sql = sql.format(self._table, ','.join(values[0]),
                              ','.join(placeholder for _ in values[0]))
        return self

    def update(self, values: str):
        '''
        Examples
        --------
        >>> db.table.update("id = 1").execute()
        '''
        self.chk_str(values)
        self.sql = "UPDATE {0} SET {1}".format(self._table, values)
        return self

    def delete(self):
        '''
        Examples
        --------
        >>> db.table.delete().execute()
        '''
        self.sql = "DELETE FROM {0}".format(self._table)
        return self

    def truncate(self):
        '''
        Examples
        --------
        >>> db.table.truncate().execute()
        '''
        sql = 'TRUNCATE TABLE {0};'
        self.sql = sql.format(self._table)
        return self

    def where(self, condition: str, parameters=()):
        '''
        Examples
        --------
        >>> db.table.select().where("id = 1").execute(printty=True)
        >>> db.table.select().where("id = ?", (1,)).execute(printty=True)
        >>> db.table.update("name = 'user'").where("id = 1").execute()
        >>> db.table.delete().where("id = %s", (1,)).execute()
        '''
        if parameters:
            self.parameters = parameters
        else:
            self.chk_str(condition)
        self.sql += ''' WHERE {0}'''.format(condition)
        return self

    def and_(self, condition: str):
        '''
        Examples
        --------
        >>> db.table.select().where("id = 1").and_("name = 'user'").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += ''' AND {0}'''.format(condition)
        return self

    def AND(self, condition: str):
        '''
        Examples
        --------
        >>> db.table.select().where("id = 1").AND("name = 'user'").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += ''' AND {0}'''.format(condition)
        return self

    def or_(self, condition: str):
        '''
        Examples
        --------
        >>> db.table.select().where("id = 1").or_("name = 'user'").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += ''' OR {0}'''.format(condition)
        return self

    def OR(self, condition: str):
        '''
        Examples
        --------
        >>> db.table.select().where("id = 1").OR("name = 'user'").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += ''' OR {0}'''.format(condition)
        return self

    def group(self, by: str):
        '''
        Examples
        --------
        >>> db.table.select().group("name").execute(printty=True)
        '''
        self.chk_str(by)
        self.sql += " GROUP BY {0}".format(by)
        return self

    def order(self, by: str):
        '''
        Examples
        --------
        >>> db.table.select().order("name").execute(printty=True)
        '''
        self.chk_str(by)
        self.sql += " ORDER BY {0}".format(by)
        return self

    def having(self, condition: str):
        '''
        Examples
        --------
        >>> db.table.select().group("name").having("name = 'user'").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += ''' HAVING {0}'''.format(condition)
        return self

    def asc(self):
        '''
        Examples
        --------
        >>> db.table.select().order("id").asc().execute(printty=True)
        '''
        self.sql += " ASC"
        return self

    def desc(self):
        '''
        Examples
        --------
        >>> db.table.select().order("id").desc().execute(printty=True)
        '''
        self.sql += " DESC"
        return self

    def inner_join(self, table, condition):
        '''
        Examples
        --------
        >>> db.table.select().inner_join("table", "table0.id = table.id").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += " INNER JOIN {0} ON {1}".format(table, condition)
        return self

    def left_join(self, table, condition):
        '''
        Examples
        --------
        >>> db.table.select().left_join("table", "table0.id = table.id").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += " LEFT JOIN {0} ON {1}".format(table, condition)
        return self

    def right_join(self, table, condition):
        '''
        Examples
        --------
        >>> db.table.select().right_join("table", "table0.id = table.id").execute(printty=True)
        '''
        self.chk_str(condition)
        self.sql += " RIGHT JOIN {0} ON {1}".format(table, condition)
        return self

    def limit(self, number: int):
        '''
        Examples
        --------
        >>> db.table.select().limit(10).execute(printty=True)
        '''
        self.chk_str(number)
        self.sql += " LIMIT {0}".format(number)
        return self

    def duplicate_table(self, table: str, with_data=True):
        '''
        Examples
        --------
        >>> db.table.duplicate_table("newtable")
        '''
        results = self.show_create(printty=False)
        sql = results[0][1].replace(self._table, table)
        try:
            self.sql = sql
            self.execute()
            if with_data:
                sql = "INSERT INTO {0} SELECT * FROM {1};"
                self.sql = sql.format(table, self._table)
                self.execute()
        except Exception as e:
            print("Warning:", e)
        self.show_tables()
