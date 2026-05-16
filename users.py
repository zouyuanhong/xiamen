# coding:utf-8
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# coding:utf-8
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify
import re
import time
from tool.MysqlHelper import MysqlHelper
from config.config import db_config



mysql_helper = MysqlHelper(db_config)
# 创建蓝图对象
user_bp = Blueprint("user", __name__)

@user_bp.route('/')
def index():
    # 检查用户是否已登录
    if 'user_logged_in' in session:
        username = session['username']
        return render_template('user_main.html', username=username)  # 展示页面
    else:
        return redirect(url_for('user.login'))

# user-info
@user_bp.route('/getUserInfo')
def user_info():
    username = session['username']
    # 通过 username 查询用户信息
    sql = "select * from user where username='{}'".format(username)
    user_info = mysql_helper.select(sql)
    return jsonify({'code': 200, 'msg': '查询成功', 'data': user_info})


@user_bp.route('/login')
def login():
    return render_template('login.html')  # 登录页面


#updateUserInfo
@user_bp.route('/updateUserInfo', methods=['POST'])
def update_user_infos():
    data = request.get_json()
    type = data.get('type')
    # 如果 type不为空
    if type:
        # 如果 type = 绑定微信
        if type == '绑定微信':
            # 获取微信号
            wechat = data.get('value')
            # 获取id
            id = int(data.get('id'))
            # 更新用户信息
            sql = "update user set wechat='{}' where id={}".format(wechat, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from user where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "密保手机":
            phone = data.get('value')
            id = int(data.get('id'))
            sql = "update user set security_phone='{}' where id={}".format(phone, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from user where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "密保邮箱":
            email = data.get('value')
            id = int(data.get('id'))
            sql = "update user set security_email='{}' where id={}".format(email, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from user where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "绑定QQ":
            qq = data.get('value')
            id = int(data.get('id'))
            sql = "update user set qq='{}' where id={}".format(qq, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from user where id={} for update".format(
                    id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
    id = data.get('id')
    email = data.get('email')
    nickname = data.get('nickname')
    personal_insight = data.get('personal_insight')
    address = data.get('address')
    phone = data.get('phone')
    sql = "update user set email='{}',nickname='{}',personal_insight='{}',address='{}',phone='{}' where id={}".format(
        email, nickname, personal_insight, address, phone, id)
    f = mysql_helper.execute_sql(sql)
    if f:
        return jsonify({'code': 200, 'msg': '修改成功'})
    else:
        return jsonify({'code': 500, 'msg': '修改失败'})

@user_bp.route('/loginByPassword', methods=['POST'])
def do_login():
    # 登录处理逻辑...
    data = request.get_json()
    username = data.get('name')
    password = data.get('password')
    sql = "select * from user where username='{}' and password='{}'".format(username, password)
    f = mysql_helper.select(sql)
    if f:
        # 设置 session
        session['user_logged_in'] = True
        session['is_user'] = True
        # 设置昵称
        session['username'] = username
        # 更新登录时间
        current_timestamp = int(time.time())
        update_sql = "UPDATE user SET login_time = {} WHERE username = '{}'".format(current_timestamp, username)
        mysql_helper.execute_sql(update_sql)
        return jsonify({'code': 200, 'msg': '登录成功'})
    else:
        return jsonify({'code': 500, 'msg': '登录失败'})


# 注册
@user_bp.route('/addUser', methods=['POST'])
def register():
    # 获取 POST 请求提交的数据
    data = request.get_json()
    username = data.get('name')
    password = data.get('password')
    create_time = int(time.time())  # 获取当前时间戳
    sql = "INSERT INTO user (`username`, `password`, `create_time`) VALUES ('{}', '{}', {})".format(username, password, create_time)
    f = mysql_helper.execute_sql(sql)
    if f:
        return jsonify({'code': 200, 'msg': '注册成功'})
    else:
        return jsonify({'code': 500, 'msg': '注册失败'})


@user_bp.before_request
def before_requre():
    pat = re.compile(r'^/assets')
    if re.search(pat, request.path):
        return


@user_bp.route("/page/**")
def page_view():
    url_for('static', filename='page')
    return send_from_directory('static', 'page')

#changePassword
@user_bp.route('/changePassword', methods=['POST'])
def change_password():
    # 获取 PoST 请求提交的数据
    data = request.get_json()
    oldPsw = data.get('oldPsw')
    newPsw = data.get('newPsw')
    rePsw = data.get('rePsw')
    username = session['username']
    sql = "select * from user where username='{}' and password='{}'".format(username, oldPsw)
    f = mysql_helper.select(sql)
    if f:
        if newPsw == rePsw:
            sql = "update user set password='{}' where username='{}'".format(newPsw, username)
            f = mysql_helper.execute_sql(sql)
            if f:
                # todo:修改成功后，需要重新登录
                session.pop('user_logged_in', None)
                return jsonify({'code': 200, 'msg': '修改成功'})
            else:
                return jsonify({'code': 500, 'msg': '修改失败'})
        else:
            return jsonify({'code': 500, 'msg': '两次密码不一致'})
    else:
        return jsonify({'code': 500, 'msg': '输入错误，请重新输入'})


@user_bp.route('/logout')
def logout():
    session.pop('user_logged_in', None)
    return jsonify({'code': 200, 'msg': '退出成功'})
