# coding:utf-8
import time
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify


from tool.MysqlHelper import MysqlHelper
from config.config import db_config



mysql_helper = MysqlHelper(db_config)
# 创建蓝图对象
data_management_bp = Blueprint("data_management", __name__)



@data_management_bp.route('/metadata_list', methods=['GET'])
def metadata_list():
    # 渲染模板文件
    return render_template('metadata_list.html')



@data_management_bp.route('/product', methods=['GET', 'POST', 'PUT', 'DELETE'])
def manage_product():
    if request.method == 'GET':
        # 读取所有就业数据，支持分页和过滤
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        offset = (page - 1) * limit
        学历 = request.args.get('学历')
        所属行业 = request.args.get('所属行业')
        企业性质 = request.args.get('企业性质')

        where_clause = ""
        if 学历:
            where_clause += f" WHERE 学历 = '{学历}'"
        if 所属行业:
            where_clause += f" {'AND' if where_clause else 'WHERE'} 所属行业 LIKE '%{所属行业}%'"
        if 企业性质:
            where_clause += f" {'AND' if where_clause else 'WHERE'} 企业性质 LIKE '%{企业性质}%'"

        count_sql = f"SELECT COUNT(*) as count FROM product{where_clause}"
        count_result = mysql_helper.select(count_sql)
        total = count_result[0] if count_result else 0

        sql = f"SELECT * FROM product{where_clause} LIMIT {limit} OFFSET {offset}"
        result = mysql_helper.selectall_dict(sql)
        return jsonify({
            "code": 0,
            "msg": "" if result else "未找到就业数据",
            "count": total,
            "data": result
        })

    elif request.method == 'POST':
        # 添加新的就业数据
        data = request.json
        create_time = int(time.time())
        data['create_time'] = create_time
        columns = ', '.join(data.keys())
        values = ', '.join([f"'{v}'" if v is not None else "NULL" for v in data.values()])
        sql = f"INSERT INTO product ({columns}) VALUES ({values})"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '就业数据添加成功'}), 201
        return jsonify({'code': 1, 'msg': '就业数据添加失败'}), 500

    elif request.method == 'PUT':
        # 更新就业数据
        data = request.json
        id = data.pop('id')
        create_time = int(time.time())
        set_clause = ', '.join([f"`{k}`='{v}'" if v is not None else f"`{k}`=NULL" for k, v in data.items()])
        sql = f"UPDATE product SET {set_clause} WHERE id='{id}'"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '就业数据更新成功'})
        return jsonify({'code': 1, 'msg': '就业数据更新失败'}), 500

    elif request.method == 'DELETE':
        # 删除就业数据
        data = request.json
        sql = f"DELETE FROM product WHERE id={data['id']}"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '就业数据删除成功'})
        return jsonify({'code': 1, 'msg': '就业数据删除失败'}), 500

