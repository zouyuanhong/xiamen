# coding:utf-8
import time
import random
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify
from datetime import datetime, timedelta

from tool.MysqlHelper import MysqlHelper

from config.config import db_config



mysql_helper = MysqlHelper(db_config)
# 创建蓝图对象
user_management_bp = Blueprint("user_management", __name__)




@user_management_bp.route('/user_management_list', methods=['GET'])
def user_management_list():
    # 渲染模板文件
    return render_template('user_management.html')


@user_management_bp.route('/user_management', methods=['GET', 'POST', 'PUT', 'DELETE'])
def manage_users():
    if request.method == 'GET':
        # 读取所有用户数据，支持分页
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        offset = (page - 1) * limit

        count_sql = "SELECT COUNT(*) as count FROM user"
        count_result = mysql_helper.select(count_sql)
        total = count_result[0] if count_result else 0

        sql = f"SELECT * FROM user LIMIT {limit} OFFSET {offset}"
        result = mysql_helper.selectall_dict(sql)
        if result:
            return jsonify({
                "code": 0,
                "msg": "",
                "count": total,
                "data": result
            })
        return jsonify({'code': 1, 'msg': '未找到用户数据', 'count': 0, 'data': []}), 404

    elif request.method == 'POST':
        # 添加新用户
        data = request.json
        columns = ', '.join(data.keys())
        values = ', '.join([f"'{v}'" for v in data.values()])
        sql = f"INSERT INTO user ({columns}) VALUES ({values})"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '用户添加成功'}), 201
        return jsonify({'code': 1, 'msg': '用户添加失败'}), 500

    elif request.method == 'PUT':
        # 更新用户信息
        data = request.json
        user_id = data.pop('id')
        set_clause = ', '.join([f"{k}='{v}'" for k, v in data.items()])
        sql = f"UPDATE user SET {set_clause} WHERE id={user_id}"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '用户信息更新成功'})
        return jsonify({'code': 1, 'msg': '用户信息更新失败'}), 500

    elif request.method == 'DELETE':
        # 删除用户
        data = request.json
        sql = f"DELETE FROM user WHERE id={data['id']}"
        if mysql_helper.execute_sql(sql):
            return jsonify({'code': 0, 'msg': '用户删除成功'})
        return jsonify({'code': 1, 'msg': '用户删除失败'}), 500

@user_management_bp.route('/dashboard')
def dashboard_data():
    # 用户总量
    user_count_sql = "SELECT COUNT(*) as count FROM user"
    user_count_result = mysql_helper.select(user_count_sql)
    total_users = user_count_result[0] if user_count_result else 0

    # 数据总量
    data_count_sql = "SELECT COUNT(*) as count FROM product"
    data_count_result = mysql_helper.select(data_count_sql)
    total_data = data_count_result[0] if data_count_result else 0

    # 数据增长趋势（最近7天）
    end_date = int(time.time())
    start_date = end_date - 7 * 24 * 60 * 60
    data_trend_sql = f"""
    SELECT DATE(FROM_UNIXTIME(create_time)) as date, COUNT(*) as count
    FROM product
    WHERE create_time BETWEEN {start_date} AND {end_date}
    GROUP BY DATE(FROM_UNIXTIME(create_time))
    ORDER BY date
    """
    data_trend_result = mysql_helper.selectall_dict(data_trend_sql)
    data_trend = {item['date'].strftime('%Y-%m-%d'): item['count'] for item in data_trend_result}

    # 用户增长趋势（最近7天）
    user_trend_sql = f"""
    SELECT DATE(FROM_UNIXTIME(create_time)) as date, COUNT(*) as count
    FROM user
    WHERE create_time BETWEEN {start_date} AND {end_date}
    GROUP BY DATE(FROM_UNIXTIME(create_time))
    ORDER BY date
    """
    user_trend_result = mysql_helper.selectall_dict(user_trend_sql)
    user_trend = {item['date'].strftime('%Y-%m-%d'): item['count'] for item in user_trend_result}

    # 最新动态（最近5条登录记录）
    latest_news_sql = """
    SELECT username, login_time
    FROM user
    WHERE login_time IS NOT NULL
    ORDER BY login_time DESC
    LIMIT 5
    """
    latest_news_result = mysql_helper.selectall_dict(latest_news_sql)
    latest_news = [
        {
            "content": f"用户 {item['username']} 登录了系统",
            "time": datetime.fromtimestamp(item['login_time']).strftime('%Y-%m-%d %H:%M:%S')
        }
        for item in latest_news_result
    ]

    # 生成过去7天的日期列表
    date_list = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]

    # 填充可能缺失的日期数据
    for date in date_list:
        if date not in data_trend:
            data_trend[date] = 0
        if date not in user_trend:
            user_trend[date] = 0

    return jsonify({
        "totalData": total_data,  # 数据总量
        "todayNew": random.randint(1, 10),  # 随机生成
        "activeUsers": total_users,  # 用户总量
        "systemLoad": random.randint(20, 80),  # 随机生成
        "dataTrend": {  # 数据增长趋势
            "dates": date_list,
            "values": [data_trend[date] for date in date_list]
        },
        "userTrend": {  # 用户增长趋势
            "dates": date_list,
            "values": [user_trend[date] for date in date_list]
        },
        "latestNews": latest_news  # 最新动态
    })

@user_management_bp.route('/upgrade_to_admin', methods=['POST'])
def upgrade_to_admin():
    data = request.json
    user_id = data.get('id')

    # 获取用户信息
    user_sql = f"SELECT * FROM user WHERE id = {user_id}"
    user_info = mysql_helper.selectall_dict(user_sql)

    if not user_info:
        return jsonify({'code': 1, 'msg': '用户不存在', 'count': 0, 'data': []})

    user = user_info[0]

    # 插入到管理员表
    admin_columns = [
        'username', 'password', 'email', 'nickname', 'personal_insight',
        'address', 'phone', 'security_phone', 'security_email', 'qq', 'wechat'
    ]
    admin_values = [user.get(col, 'NULL') for col in admin_columns]
    admin_values_str = ', '.join([f"'{val}'" if val != 'NULL' else 'NULL' for val in admin_values])

    insert_admin_sql = f"""
    INSERT INTO admin ({', '.join(admin_columns)})
    VALUES ({admin_values_str})
    """
    mysql_helper.execute_sql(insert_admin_sql)

    # 从用户表删除
    delete_user_sql = f"DELETE FROM user WHERE id = {user_id}"
    mysql_helper.execute_sql(delete_user_sql)

    return jsonify({'code': 0, 'msg': '用户成功升级为管理员', 'count': 1, 'data': []})
