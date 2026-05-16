# coding:utf-8
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify
import re
from tool.MysqlHelper import MysqlHelper
from config.config import db_config



mysql_helper = MysqlHelper(db_config)
# 创建蓝图对象
admin_bp = Blueprint("admin", __name__)

# 第一个参数 是为了区分不同文件 为了交叉调用的 和下面是一致的 类似于你要去user文件调用他的某一个函数 就需要知道他本身
# 第一个参数是什么

# 管理员主页路由
@admin_bp.route('/admin')
def admin_index():
    # 检查管理员是否已登录
    if 'user_logged_in' in session:
        admin_username = session['username']
        is_user = session['is_user']
        return render_template('admin_main.html', admin_username=admin_username, is_user=is_user)
    else:
        return redirect(url_for('user.login'))
        # 重定向到登录页面，这个user.是为了在不同的文件中调用不同的函数；比如这里没有写管理员的单独登陆，直接是综合的
        # 所以需要调用一次即可


# 管理员界面信息查询
# user-info
@admin_bp.route('/getUserInfo_admin')
def user_infos():
    username = session['username']
    # 通过 username 查询用户信息
    sql = "select * from admin where username='{}'".format(username)
    user_info = mysql_helper.select(sql)
    return jsonify({'code': 200, 'msg': '查询成功', 'data': user_info})



# 管理员
@admin_bp.route('/updateUserInfo_admin', methods=['POST'])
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
            sql = "update admin set wechat='{}' where id={}".format(wechat, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from admin where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "密保手机":
            phone = data.get('value')
            id = int(data.get('id'))
            sql = "update admin set security_phone='{}' where id={}".format(phone, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from admin where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "密保邮箱":
            email = data.get('value')
            id = int(data.get('id'))
            sql = "update admin set security_email='{}' where id={}".format(email, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from admin where id={}".format(id)
                user_info = mysql_helper.select(sql)
                return jsonify({'code': 200, 'msg': '绑定成功', 'data': user_info})
            else:
                return jsonify({'code': 500, 'msg': '绑定失败'})
        if type == "绑定QQ":
            qq = data.get('value')
            id = int(data.get('id'))
            sql = "update admin set qq='{}' where id={}".format(qq, id)
            f = mysql_helper.execute_sql(sql)
            if f:
                # 查询最新的用户信息
                sql = "select `security_phone`,`security_email`,`qq`,`wechat` from admin where id={} for update".format(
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
    sql = "update admin set email='{}',nickname='{}',personal_insight='{}',address='{}',phone='{}' where id={}".format(
        email, nickname, personal_insight, address, phone, id)
    f = mysql_helper.execute_sql(sql)
    if f:
        return jsonify({'code': 200, 'msg': '修改成功'})
    else:
        return jsonify({'code': 500, 'msg': '修改失败'})



# 管理员登陆
@admin_bp.route('/adminLogin', methods=['POST'])
def do_logins():
    # 登录处理逻辑...
    data = request.get_json()
    username = data.get('adminName')
    password = data.get('adminPassword')
    print(username, password)
    sql = "select * from admin where username='{}' and password='{}'".format(username, password)
    f = mysql_helper.select(sql)
    if f:
        # 设置 session
        session['user_logged_in'] = True
        session['is_user'] = False
        # 设置昵称
        session['username'] = username
        return jsonify({'code': 200, 'msg': '登录成功'})
    else:
        return jsonify({'code': 500, 'msg': '登录失败'})

# 注册管理员
@admin_bp.route('/addAdmin', methods=['POST'])
def registers():
    # 获取 PoST 请求提交的数据
    data = request.get_json()
    username = data.get('adminName')
    password = data.get('adminPassword')
    print(username, password)
    sql = "insert into admin (`username`,`password`) values ('{}','{}')".format(username, password)
    f = mysql_helper.execute_sql(sql)
    if f:
        return jsonify({'code': 200, 'msg': '注册成功'})
    else:
        return jsonify({'code': 500, 'msg': '注册失败'})

@admin_bp.before_request
def before_requre():
    pat = re.compile(r'^/assets')
    if re.search(pat, request.path):
        return

@admin_bp.route("/page/**")
def page_view():
    url_for('static', filename='page')
    return send_from_directory('static', 'page')

# changePassword 管理员修改密码,需要再admin.js和tpl目录下新增一个修改密码的HTML
@admin_bp.route('/changePassword_admin', methods=['POST'])
def change_passwords():
    # 获取 PoST 请求提交的数据
    data = request.get_json()
    oldPsw = data.get('oldPsw')
    newPsw = data.get('newPsw')
    rePsw = data.get('rePsw')
    username = session['username']
    sql = "select * from admin where username='{}' and password='{}'".format(username, oldPsw)
    f = mysql_helper.select(sql)
    if f:
        if newPsw == rePsw:
            sql = "update admin set password='{}' where username='{}'".format(newPsw, username)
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

# 管理员登出路由
@admin_bp.route('/adminLogout')
def admin_logout():
    session.pop('user_logged_in', None)
    session.pop('is_user', None)
    session.pop('username', None)
    return redirect(url_for('user.login'))

