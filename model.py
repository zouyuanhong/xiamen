# coding:utf-8
from flask import Blueprint, jsonify
from flask import Flask, render_template, request, session, redirect, url_for, send_from_directory, jsonify
import re
import pandas as pd
import joblib

# 创建蓝图对象
model_bp = Blueprint("model", __name__)


def get_unique_values_from_csv():
    # 读取 CSV 文件
    df = pd.read_csv('./models/model.csv')

    def get_top_values(column):
        return df[column].value_counts().head(100).index.tolist()

    岗位名称 = get_top_values('岗位名称')
    公司名称 = get_top_values('公司名称')
    工作经验 = get_top_values('工作经验')
    学历 = get_top_values('学历')
    企业性质 = get_top_values('企业性质')
    公司规模 = get_top_values('公司规模')
    任职要求 = get_top_values('任职要求')
    所属行业 = get_top_values('所属行业')
    回复速度 = get_top_values('回复速度')
    地区 = get_top_values('地区')
    搜索关键词 = get_top_values('搜索关键词')

    return {
        "岗位名称": 岗位名称,
        "公司名称": 公司名称,
        "工作经验": 工作经验,
        "学历": 学历,
        "企业性质": 企业性质,
        "公司规模": 公司规模,
        "任职要求": 任职要求,
        "所属行业": 所属行业,
        "回复速度": 回复速度,
        "地区": 地区,
        "搜索关键词": 搜索关键词,
    }


# 提供可选项给前端
@model_bp.route('/getOptions', methods=['GET'])
def get_options():
    options_data = get_unique_values_from_csv()
    return jsonify(options_data)



model = joblib.load("./models/model.pkl")  # 替换为你的模型路径


# 处理预测请求 index页面
@model_bp.route('/predict', methods=['POST'])
def predict():
    data = request.get_json()

    # 获取请求数据
    岗位名称 = data.get('岗位名称')  # 岗位名称
    公司名称 = data.get('公司名称')  # 公司名称
    工作经验 = data.get('工作经验')  # 工作经验
    学历 = data.get('学历')  # 学历
    企业性质 = data.get('企业性质')  # 企业性质
    公司规模 = data.get('公司规模')  # 公司规模
    任职要求 = data.get('任职要求')  # 任职要求
    所属行业 = data.get('所属行业')  # 所属行业
    回复速度 = data.get('回复速度')  # 回复速度
    薪资发放次数 = data.get('薪资发放次数')  # 薪资发放次数
    地区 = data.get('地区')  # 地区
    搜索关键词 = data.get('搜索关键词')  # 搜索关键词

    # 将数据组合成模型所需的输入格式（严格保持字段顺序）
    input_data = pd.DataFrame({
        "岗位名称": [岗位名称],
        "公司名称": [公司名称],
        "工作经验": [工作经验],
        "学历": [学历],
        "企业性质": [企业性质],
        "公司规模": [公司规模],
        "任职要求": [任职要求],
        "所属行业": [所属行业],
        "回复速度": [回复速度],
        "薪资发放次数": [薪资发放次数],
        "地区": [地区],
        "搜索关键词": [搜索关键词]
    })

    print(input_data)
    # 使用模型进行预测
    prediction_value = model.predict(input_data)
    print(round(prediction_value[0], 3))

    return jsonify({"prediction": round(prediction_value[0], 3)})  # 返回预测结果