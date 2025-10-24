#!/usr/bin/env python3
#-*- coding: utf-8 -*-

import sys
import traceback

from nmsql import MySQL
from flask import Flask, Response, request

app = Flask(__name__)

country = MySQL()


@app.route('/')
def index():
    return "Hello World!"


@app.route('/areas', methods=['GET'])
def areas():
    area = request.values.get("name")

    datas = country.areas.select(
        "concat(provinces.name, cities.name, areas.name)"
        ).inner_join(
        "cities", "areas.cityCode = cities.code"
        ).inner_join(
        "provinces", "areas.provinceCode = provinces.code"
        ).where("areas.name like '%{}%'".format(area)).execute()
        #).where("areas.name like %s", ("%{}%".format(area),)).execute()

    def gen(datas):
        for data in datas:
            for d in data:
                yield d + '<br>'
    return Response(gen(datas))


def main(argv=None):
    if argv is None:
        argv = sys.argv

    app.run()

    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
