# coding:utf-8
from flask import Blueprint, jsonify
from flask import Flask, jsonify, render_template
import pandas as pd
import mysql.connector

DB_CFG = dict(
    host="localhost",
    user="root",
    password="123456",
    database="xiamen",
    charset="utf8mb4"
)


def get_conn():
    return mysql.connector.connect(**DB_CFG)


def read_sql(sql, params=None):
    conn = get_conn()
    try:
        df = pd.read_sql(sql, conn, params=params)
        return df
    finally:
        conn.close()


# 创建蓝图对象
big_page_bp = Blueprint("big_page", __name__, url_prefix="/api")


# =========================
# 统一：成功/失败响应
# =========================
def ok(data):
    return jsonify({"success": True, "data": data})


def fail(msg):
    return jsonify({"success": False, "error": str(msg)}), 500


@big_page_bp.route("/big_page")
def big_page_index():
    return render_template("index.html")  # 前端保持你的大屏布局与配色


# ==== 放在文件靠上位置，工具函数 ====
def table_exists(table_name):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                    (DB_CFG['database'], table_name))
        return cur.fetchone() is not None
    finally:
        conn.close()


def try_read(sql, params=None):
    """出错不抛 500，返回空 df"""
    try:
        return read_sql(sql, params)
    except Exception as e:
        # 这里也可以 print(e) 方便调试
        return pd.DataFrame()


# 数字卡片
# ==== /api/summary ====
@big_page_bp.route("/summary")
def api_summary():
    try:
        # 优先用“岗位表/候选表”
        demand_cnt = 0
        supply_cnt = 0
        if table_exists("xiamen_data"):
            df = try_read("SELECT COUNT(1) AS cnt FROM xiamen_data")
            demand_cnt = int(df.iloc[0]["cnt"]) if not df.empty else 0
        # 你若无 candidates，用岗位表顶上
        if table_exists("xiamen_data"):
            df2 = try_read("SELECT COUNT(1) AS cnt FROM xiamen_data WHERE location='思明'")
            supply_cnt = int(df2.iloc[0]["cnt"]) if not df2.empty else 0
        else:
            supply_cnt = demand_cnt // 2  # 占位

        # 再兜底
        if demand_cnt == 0 and supply_cnt == 0:
            demand_cnt, supply_cnt = 0, 0

        return ok({"demand": demand_cnt, "supply": supply_cnt})
    except Exception as e:
        return fail(e)


# ==== /api/industries 左上柱状图 ====
@big_page_bp.route("/industries")
def api_industries():
    try:
        views = []

        # 视图1：不同学历的平均月薪
        if table_exists("education_avg_salary"):
            df = try_read("SELECT education, avg_monthly_salary FROM education_avg_salary;")
            if not df.empty:
                views.append({
                    "key": "edu",  # 用于前端切换
                    "title": "不同学历的平均月薪",  # series 名 & 图表标题辅助
                    "x": df["education"].tolist(),
                    "y": [float(v) for v in df["avg_monthly_salary"].tolist()]
                })

        # 视图2：不同公司类型的平均月薪
        if table_exists("company_type_avg_salary"):
            df = try_read("SELECT company_type, avg_monthly_salary FROM company_type_avg_salary;")
            if not df.empty:
                views.append({
                    "key": "ctype",
                    "title": "不同公司类型的平均月薪",
                    "x": df["company_type"].tolist(),
                    "y": [float(v) for v in df["avg_monthly_salary"].tolist()]
                })

        return ok({"views": views})
    except Exception as e:
        return fail(e)


# ==== /api/learning 左中折线 ====
@big_page_bp.route("/learning")
def api_learning():
    try:
        # 读取表
        sql = """
            SELECT `location`   AS city,
                   AVG(`monthly_salary`) AS avg_salary,
                   MAX(`monthly_salary`) AS max_salary,
                   MIN(`monthly_salary`) AS min_salary,
                   COUNT(*)       AS job_cnt
            FROM `xiamen_data`
            WHERE `location` IS NOT NULL AND `monthly_salary` IS NOT NULL
            GROUP BY `location`
            ORDER BY job_cnt DESC
        """
        df = try_read(sql)
        return ok({
            "cities": df["city"].tolist(),
            "avg": [float(v) for v in df["avg_salary"].tolist()],
            "max": [float(v) for v in df["max_salary"].tolist()],
            "min": [float(v) for v in df["min_salary"].tolist()],
            "count": [int(v) for v in df["job_cnt"].tolist()]
        })
    except Exception as e:
        return fail(e)


# ==== /api/age_pie 左下饼 ====
@big_page_bp.route("/age_pie")
def api_age_pie():
    try:
        # 直接查 work_experience_count
        df = try_read("SELECT work_experience, count FROM work_experience_count;")

        if not df.empty:
            labels = df["work_experience"].tolist()
            values = df["count"].tolist()
        else:
            # 空表时兜底
            labels = ["无经验", "1-3年", "3-5年", "5-10年", "10年以上"]
            values = [0, 0, 0, 0, 0]

        return ok({"labels": labels, "values": values})
    except Exception as e:
        return fail(e)


# ==== /api/skills_bar 右上横条 ====
@big_page_bp.route("/skills_bar")
def api_skills_bar():
    try:
        names = [];
        vals = [];
        tags = []
        if table_exists("job_skills") and table_exists("job_posts"):
            df = try_read("""
             SELECT js.skill, COUNT(*) cnt
             FROM job_posts jp JOIN job_skills js ON js.job_id=jp.id
             WHERE jp.province='广东' GROUP BY js.skill ORDER BY cnt DESC LIMIT 5
            """)
            if not df.empty:
                names = df["skill"].tolist()
                maxv = df["cnt"].max()
                vals = (df["cnt"] / maxv * 100).round().astype(int).tolist()
                tags = ["精通" if v >= 85 else "熟练" if v >= 70 else "掌握" for v in vals]
        if not names:
            names = ["Java", "PHP", "GO", "HTML5", "VUE"]
            vals = [90, 80, 75, 65, 65]
            tags = ["精通", "熟练", "熟练", "掌握", "掌握"]
        return ok({"names": names, "values": vals, "tags": tags})
    except Exception as e:
        return fail(e)


# 右中
# ==== /api/company_flow  ====
@big_page_bp.route("/company_flow")
def api_company_flow():
    try:
        views = []
        # 视图1：
        if table_exists("top_10_keywords_avg_monthly_salary"):
            df = try_read("SELECT keywords, avg_monthly_salary FROM `top_10_keywords_avg_monthly_salary`;")
            if not df.empty:
                views.append({
                    "key": "top10",  # 用于前端切换
                    "title": "搜索岗位平均薪资排名前10",  # series 名 & 图表标题辅助
                    "x": df["keywords"].tolist(),
                    "y": [float(v) for v in df["avg_monthly_salary"].tolist()]
                })

        # 视图2：
        if table_exists("bottom_10_keywords_avg_monthly_salary"):
            df = try_read("SELECT keywords, avg_monthly_salary FROM `bottom_10_keywords_avg_monthly_salary`;")
            if not df.empty:
                views.append({
                    "key": "bottom10",
                    "title": "搜索岗位平均薪资排名后10",
                    "x": df["keywords"].tolist(),
                    "y": [float(v) for v in df["avg_monthly_salary"].tolist()]
                })

        return ok({"views": views})
    except Exception as e:
        return fail(e)


# ==== /api/region_share 右下玫瑰 ====
@big_page_bp.route("/region_share")
def api_region_share():
    try:
        data = []
        df = try_read("SELECT education, count FROM education_count;")

        if not df.empty:
            data = [
                {"name": str(n) if pd.notna(n) else "未知", "value": int(v)}
                for n, v in zip(df["education"], df["count"])
            ]
        return ok({"data": data})
    except Exception as e:
        return fail(e)


@big_page_bp.route("/job_title_wordcloud")
def api_job_title_wordcloud():
    """岗位名称词云接口"""
    try:
        df = try_read("SELECT job_title FROM `xiamen_data`;")
        if not df.empty:
            words = []
            for t in df["job_title"].dropna():
                for w in str(t).replace("/", " ").replace("、", " ").split():
                    if w.strip():
                        words.append(w.strip())
            s = pd.Series(words).value_counts().head(100)
            data = [{"name": k, "value": int(v)} for k, v in s.items()]
        else:
            data = [
                {"name": "Python开发", "value": 50},
                {"name": "Java工程师", "value": 40},
                {"name": "数据分析", "value": 30}
            ]
        return ok(data)  # 🚨 这里不要再套一层 {"data": data}
    except Exception as e:
        return fail(e)


@big_page_bp.route("/location_salary_map")
def api_location_salary_map():
    """厦门各区平均薪资地图接口"""
    try:
        df = try_read("""
            SELECT location, AVG(monthly_salary) AS avg_salary
            FROM `xiamen_data`
            WHERE location IS NOT NULL AND monthly_salary IS NOT NULL
            GROUP BY location;
        """)

        # =========================
        # 1. 地区映射：街道/片区 -> 厦门六区
        # =========================
        district_map = {
            "思明": "思明区",
            "莲前": "思明区",
            "筼筜": "思明区",
            "厦门": "思明区",

            "湖里": "湖里区",
            "禾山": "湖里区",
            "殿前": "湖里区",

            "集美": "集美区",
            "杏滨": "集美区",
            "灌口": "集美区",
            "后溪": "集美区",

            "海沧": "海沧区",
            "东孚": "海沧区",
            "嵩屿": "海沧区",

            "同安": "同安区",
            "西柯": "同安区",
            "洪塘": "同安区",
            "五显": "同安区",
            "内厝": "同安区",

            "翔安": "翔安区",
            "新店": "翔安区",
            "马巷": "翔安区",
            "香山": "翔安区",
            "民安": "翔安区",

            # 已经是标准区名时也兼容
            "思明区": "思明区",
            "湖里区": "湖里区",
            "集美区": "集美区",
            "海沧区": "海沧区",
            "同安区": "同安区",
            "翔安区": "翔安区",
        }

        if df.empty:
            data = [
                {"name": "思明区", "value": 14500},
                {"name": "湖里区", "value": 13800},
                {"name": "集美区", "value": 12100},
                {"name": "海沧区", "value": 11800},
                {"name": "同安区", "value": 10300},
                {"name": "翔安区", "value": 10900},
            ]
            return ok(data)

        # =========================
        # 2. 清洗 + 映射
        # =========================
        df["location"] = df["location"].astype(str).str.strip()
        df["district"] = df["location"].map(district_map)

        # 过滤无法映射的数据
        df = df.dropna(subset=["district"]).copy()

        if df.empty:
            data = [
                {"name": "思明区", "value": 14500},
                {"name": "湖里区", "value": 13800},
                {"name": "集美区", "value": 12100},
                {"name": "海沧区", "value": 11800},
                {"name": "同安区", "value": 10300},
                {"name": "翔安区", "value": 10900},
            ]
            return ok(data)

        # =========================
        # 3. 按区重新聚合
        # =========================
        district_salary = (
            df.groupby("district", as_index=False)["avg_salary"]
            .mean()
            .sort_values("avg_salary", ascending=False)
        )

        data = [
            {"name": str(n), "value": round(float(v), 2)}
            for n, v in zip(district_salary["district"], district_salary["avg_salary"])
        ]

        print("厦门地图数据：", data)
        return ok(data)

    except Exception as e:
        return fail(e)
