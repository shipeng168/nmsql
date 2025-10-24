#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import sys
import traceback

import nmsql


def example():
    # init database
    db_sqlite = nmsql.SQLite()
    #db_sqlite = nmsql.SQLite("db_sqlite")
    #db_sqlite = nmsql.SQLite("path/to/db_sqlite")

    #db_mysql = nmsql.MySQL()
    #db_mysql = nmsql.MySQL("db_mysql")
    #db_mysql = nmsql.MySQL(host='127.0.0.1', port=3306, user='root', password='')

    #db_postgre = nmsql.PostgreSQL()
    #db_postgre = nmsql.PostgreSQL("db_postgre")
    #db_postgre = nmsql.PostgreSQL(host='127.0.0.1', port=5432, user='postgres', password='')

    db_sqlite.db_table.create(uid='INTEGER', username="VARCHAR(8)").execute()

    db_sqlite.show_tables()

    db_sqlite.db_table.insert([1, "user1"]).execute()
    db_sqlite.db_table.insert({"uid": 2, "username": "user2"}).execute()
    db_sqlite.db_table.insert([(3, "user3"), (4, "user4")]).execute()

    db_sqlite.db_table.select().execute(printty=True)
    db_sqlite.db_table.select("username").where("uid=1").execute(printty=True)

    db_sqlite.db_table.update("username='user5'").where("uid=1").execute()

    db_sqlite.db_table.delete().where("username='user5'").execute()
    db_sqlite.db_table.select().execute(printty=True)

    db_sqlite.db_table.save_to_csv()
    db_sqlite.db_table.save_to_json()


def main(argv=None):
    if argv is None:
        argv = sys.argv

    example()

    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        traceback.print_exc()
