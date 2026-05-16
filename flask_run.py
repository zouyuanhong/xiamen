
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify

from views.users import user_bp
from views.big_page import big_page_bp
from views.admin import admin_bp
from views.data_management import data_management_bp
from views.user_management import user_management_bp
from views.model import model_bp
app = Flask(__name__, template_folder='templates', static_folder='/', static_url_path="/")
app.secret_key = '123456'


# 注册蓝图，便于管理,所有的分文件
app.register_blueprint(user_bp)
app.register_blueprint(big_page_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(data_management_bp)
app.register_blueprint(user_management_bp)
app.register_blueprint(model_bp)







if __name__ == '__main__':
    app.run(debug=True)



