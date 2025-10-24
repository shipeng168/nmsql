#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import os
import csv
import json
import datetime

from .base import NMSQL

__all__ = ['NMSQLIO']

class NMSQLIO(NMSQL):
    __slots__ = ()
    def __init__(self, database, connection):
        super().__init__(database, connection)

    @staticmethod
    def fmt_value(value, escape=True):
        if isinstance(value, str):
            if escape:
                if '\n' in value:
                    return value.replace('\n', '\\n')
                elif '\\n' in value:
                    return value.replace('\\n', '\n')
                elif '\t' in value:
                    return value.replace('\t', '\\t')
                elif '\\t' in value:
                    return value.replace('\\t', '\t')
            return value
        elif isinstance(value, datetime.datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        elif isinstance(value, datetime.date):
            return value.strftime('%Y-%m-%d')
        else:
            return value

    def _get_fname(self, fname, ftype):
        if fname:
            return fname
        else:
            fname = self.database + '-' + self._table + '.' + ftype
            return fname

    def _save_to_file(self, values):
        fields = self.description
        for value in values:
            data = {}
            # construct json dict from query result
            for i in range(len(fields)):
                data.update({fields[i]: self.fmt_value(value[i])})
            yield data

    def _load_from_file(self):
        dataset = set()
        values = self.select().execute(defetch=True)
        # format query results
        for row in values:
            tmplist = []
            for value in row:
                tmplist.append(self.fmt_value(value))
            dataset.add(tuple(tmplist))
        return dataset

    def _saving(self, fname):
        print("Saving table[%s] to file[%s] ... " %
              (self._table, fname), end='', flush=True)
        if self.issaving:
            self.issaving = False
            return self.generetch()
        values = self.select().execute(defetch=True)
        return values

    def _loading(self, fname, load_data=True):
        if not os.path.exists(fname):
            raise FileNotFoundError(fname)
        print("Loading file[%s] to table[%s] ... " %
              (fname, self._table), end='', flush=True)
        if load_data:
            data = []
            dataset = self._load_from_file()
            return data, dataset

    def _done(self, data=[]):
        print("\033[1mDone\033[0m\n")
        if data:
            self.insert(self.description, data).execute()

    def dump(self, fname=None, dumpData=True):
        '''
        Examples
        --------
        >>> db.table.dump()
        >>> db.table.dump("db-table.sql")
        '''
        fname = self._get_fname(fname, 'sql')
        sql_line_end = ';' + os.linesep
        # transcation
        stream = "BEGIN" + sql_line_end
        # table schema
        results = self.show_create(printty=False)
        create_sql = results[0][1]
        stream += create_sql.replace('CREATE TABLE', 'CREATE TABLE IF NOT EXISTS')
        stream += sql_line_end
        # table data
        datas = self._saving(fname)
        if dumpData:
            insert_sql = "INSERT INTO {0}({1}) VALUES "
            stream += insert_sql.format(self._table, ','.join(self.description))
            for data in datas:
                values = []
                for value in data:
                    values.append(self.fmt_value(value, escape=False))
                stream += str(tuple(values)).replace("None", "NULL") + ','
            stream = stream.strip(',') + sql_line_end
        stream += "COMMIT" + sql_line_end
        with open(fname, 'w') as f:
            f.write(stream)
        self._done()

    def source(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.source()
        >>> db.table.source("db-table.sql")
        '''
        fname = self._get_fname(fname, 'sql')
        self._loading(fname, load_data=False)
        with open(fname) as f:
            sqls = f.read().split(';' + os.linesep)
        self._done()
        for sql in sqls:
            if sql:
                self.sqlize(sql + ';')

    def dump_all(self, dumpData=True):
        '''
        Examples
        --------
        >>> db.dump_all()
        >>> db.dump_all(dumpData=False)
        '''
        for table in self.tables:
            self._table = table
            self.dump(dumpData=dumpData)

    def source_all(self):
        '''
        Examples
        --------
        >>> db.source_all()
        '''
        for table in self.tables:
            self._table = table
            self.source()

    def save_to_csv(self, fname=None, lineterminator=None):
        '''
        Examples
        --------
        >>> db.table.save_to_csv()
        >>> db.table.save_to_csv("db-table.csv")
        '''
        fname = self._get_fname(fname, 'csv')
        values = self._saving(fname)
        with open(fname, 'w', newline='') as f:
            csvWriter = csv.DictWriter(f, fieldnames=self.description,
                                       lineterminator=lineterminator or os.linesep,
                                       quoting=csv.QUOTE_NONNUMERIC)
            csvWriter.writeheader()
            for value in self._save_to_file(values):
                csvWriter.writerow(value)
        self._done()

    def save_to_json(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.save_to_json()
        >>> db.table.save_to_json("db-table.json")
        '''
        fname = self._get_fname(fname, 'json')
        values = self._saving(fname)
        with open(fname, 'w') as f:
            for value in self._save_to_file(values):
                data = json.dumps(value, ensure_ascii=False)
                f.write(data + os.linesep)
        self._done()

    def _save_to_xls(self, fname=None):
        import xlwt
        fname = self._get_fname(fname, 'xls')
        values = self._saving(fname)
        wb = xlwt.Workbook()
        ws = wb.add_sheet(self._table)
        cols = self.description
        # write table desc to sheet head
        for index, title in enumerate(cols):
            ws.write(0, index, title)
        # write table content
        i = 1
        for row in values:
            j = 0
            for value in row:
                value = self.fmt_value(value)
                ws.write(i, j, value)
                j += 1
            i += 1
        wb.save(fname)
        self._done()

    def _save_to_xlsx(self, fname=None):
        import openpyxl
        fname = self._get_fname(fname, 'xlsx')
        values = self._saving(fname)
        wb = openpyxl.Workbook(write_only=True)
        ws = wb.create_sheet(self._table)
        # write table desc to sheet head
        ws.append(self.description)
        # write table content
        for row in values:
            row_values = []
            for value in row:
                row_values.append(self.fmt_value(value))
            ws.append(row_values)
        wb.save(fname)
        wb.close()
        self._done()

    def save_to_excel(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.save_to_excel()
        >>> db.table.save_to_excel("db-table.xlsx")
        '''
        rowcount = self.table(self._table).select().count().execute()
        if rowcount[0][0] < 65535:
            self._save_to_xls(fname)
        else:
            self._save_to_xlsx(fname)

    def load_from_csv(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.load_from_csv()
        >>> db.table.load_from_csv("db-table.csv")
        '''
        fname = self._get_fname(fname, 'csv')
        data, dataset = self._loading(fname)
        # format file content
        with open(fname, 'r') as f:
            csvReader = csv.reader(f, quoting=csv.QUOTE_NONNUMERIC)
            next(csvReader) # pop headers
            for line in csvReader:
                value = []
                for v in line:
                    value.append(self.fmt_value(v))
                value = tuple(value)
                if value not in dataset:
                    data.append(value)
        self._done(data)

    def load_from_json(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.load_from_json()
        >>> db.table.load_from_json("db-table.json")
        '''
        fname = self._get_fname(fname, 'json')
        data, dataset = self._loading(fname)
        # format file content
        with open(fname, 'r') as f:
            for line in f:
                line = json.loads(line.strip(os.linesep))
                value = []
                for k in self.description:
                    v = self.fmt_value(line[k])
                    value.append(v)
                value = tuple(value)
                if value not in dataset:
                    data.append(value)
        self._done(data)

    def _load_from_xls(self, fname=None):
        import xlrd
        fname = self._get_fname(fname, 'xls')
        data, dataset = self._loading(fname)
        file_format = xlrd.inspect_format(fname)
        if file_format and file_format != 'xls':
            err = xlrd.FILE_FORMAT_DESCRIPTIONS[file_format]+'; not supported'
            raise TypeError(err)
        wb = xlrd.open_workbook(fname)
        sheet = wb.sheet_by_index(0)
        rows = sheet.nrows
        # format file content
        for i in range(1, rows):
            row_values = sheet.row_values(i)
            for i in range(len(row_values)):
                row_values[i] = self.fmt_value(row_values[i])
            value = tuple(row_values)
            if value not in dataset:
                data.append(value)
        self._done(data)

    def _load_from_xlsx(self, fname=None):
        import openpyxl
        fname = self._get_fname(fname, 'xlsx')
        data, dataset = self._loading(fname)
        wb = openpyxl.load_workbook(fname, read_only=True)
        sheet = wb.worksheets[0]
        rows = sheet.iter_rows(min_row=2) # skip sheet header
        # format file content
        for row in rows:
            row_values = []
            for cell in row:
                value = self.fmt_value(cell.value)
                row_values.append(value)
            value = tuple(row_values)
            if value not in dataset:
                data.append(value)
        wb.close()
        self._done(data)

    def load_from_excel(self, fname=None):
        '''
        Examples
        --------
        >>> db.table.load_from_excel()
        >>> db.table.load_from_excel("db-table.xlsx")
        '''
        try:
            try:
                self._load_from_xls(fname)
            except (TypeError, FileNotFoundError):
                self._load_from_xlsx(fname)
        except FileNotFoundError as e:
            print("'{}': No such file or directory".format(e))
        except Exception as e:
            raise e

    def _save_all_to_file(self, ftype):
        for table in self.tables:
            self._table = table
            eval("self.save_to_{0}()".format(ftype))

    def _load_all_from_file(self, ftype):
        for table in self.tables:
            self._table = table
            eval("self.load_from_{0}()".format(ftype))

    def save_all_to_csv(self):
        '''
        Examples
        --------
        >>> db.save_all_to_csv()
        '''
        self._save_all_to_file("csv")

    def save_all_to_json(self):
        '''
        Examples
        --------
        >>> db.save_all_to_json()
        '''
        self._save_all_to_file("json")

    def save_all_to_excel(self):
        '''
        Examples
        --------
        >>> db.save_all_to_excel()
        '''
        self._save_all_to_file("excel")

    def load_all_from_csv(self):
        '''
        Examples
        --------
        >>> db.load_all_from_csv()
        '''
        self._load_all_from_file("csv")

    def load_all_from_json(self):
        '''
        Examples
        --------
        >>> db.load_all_from_json()
        '''
        self._load_all_from_file("json")

    def load_all_from_excel(self):
        '''
        Examples
        --------
        >>> db.load_all_from_excel()
        '''
        self._load_all_from_file("excel")
